from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

from ..config import settings
from .circuit_breaker import CircuitBreaker, CircuitBreakerOpenError


class GitHubClientError(RuntimeError):
    pass


class GitHubClient:
    def __init__(self, base_url: str | None = None, token: str | None = None, timeout: float | None = None):
        self.base_url = (base_url or settings.github_api_base).rstrip("/")
        self.token = token if token is not None else settings.github_token
        self.timeout = timeout or settings.github_timeout_seconds
        self.breaker = CircuitBreaker(
            failure_threshold=settings.circuit_breaker_failure_threshold,
            recovery_seconds=settings.circuit_breaker_recovery_seconds,
        )

    def _headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "RepoPulse/1.0",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        self.breaker.before_call()
        url = f"{self.base_url}{path}"
        try:
            with httpx.Client(timeout=self.timeout, headers=self._headers()) as client:
                resp = client.get(url, params=params)
                resp.raise_for_status()
                self.breaker.record_success()
                return resp.json()
        except CircuitBreakerOpenError:
            raise
        except Exception as e:
            self.breaker.record_failure()
            raise GitHubClientError(f"GitHub API error: {e}") from e

    def _get_count_from_paginated(self, path: str, params: dict[str, Any] | None = None) -> int:
        """Fetch first page with per_page=1 and infer count from Link or len."""
        self.breaker.before_call()
        url = f"{self.base_url}{path}"
        p = dict(params or {})
        p["per_page"] = 1
        try:
            with httpx.Client(timeout=self.timeout, headers=self._headers()) as client:
                resp = client.get(url, params=p)
                resp.raise_for_status()
                self.breaker.record_success()
                data = resp.json()
                link = resp.headers.get("Link", "")
                # parse last page number if present
                if 'rel="last"' in link:
                    for part in link.split(","):
                        if 'rel="last"' in part:
                            # ...&page=N>
                            import re
                            m = re.search(r"[?&]page=(\d+)>; rel=\"last\"", part)
                            if m:
                                return int(m.group(1))
                if isinstance(data, list):
                    return len(data)
                return 0
        except CircuitBreakerOpenError:
            raise
        except Exception as e:
            self.breaker.record_failure()
            raise GitHubClientError(f"GitHub API error: {e}") from e

    def fetch_repo_metrics(self, owner: str, repo: str) -> dict[str, Any]:
        repo_data = self._get(f"/repos/{owner}/{repo}")
        since = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()

        commits_30d = self._get_count_from_paginated(
            f"/repos/{owner}/{repo}/commits", {"since": since}
        )
        # closed issues in last 30d (approx via state=closed, since)
        closed_issues_30d = self._get_count_from_paginated(
            f"/repos/{owner}/{repo}/issues", {"state": "closed", "since": since}
        )
        # merged PRs approximated by closed PRs count (simple for MVP)
        merged_prs_30d = self._get_count_from_paginated(
            f"/repos/{owner}/{repo}/pulls", {"state": "closed", "sort": "updated", "direction": "desc"}
        )
        contributors = self._get_count_from_paginated(
            f"/repos/{owner}/{repo}/contributors", {"anon": "true"}
        )

        stars = int(repo_data.get("stargazers_count", 0))
        forks = int(repo_data.get("forks_count", 0))
        open_issues = int(repo_data.get("open_issues_count", 0))
        watchers = int(repo_data.get("subscribers_count", 0))

        pulse_score = self.calculate_pulse_score(
            commits_30d=commits_30d,
            closed_issues_30d=closed_issues_30d,
            merged_prs_30d=merged_prs_30d,
            contributors=contributors,
            stars=stars,
            forks=forks,
        )

        return {
            "owner": repo_data.get("owner", {}).get("login", owner),
            "name": repo_data.get("name", repo),
            "full_name": repo_data.get("full_name", f"{owner}/{repo}"),
            "html_url": repo_data.get("html_url", f"https://github.com/{owner}/{repo}"),
            "description": repo_data.get("description"),
            "stars": stars,
            "forks": forks,
            "open_issues": open_issues,
            "watchers": watchers,
            "commits_30d": commits_30d,
            "closed_issues_30d": closed_issues_30d,
            "merged_prs_30d": merged_prs_30d,
            "contributors": contributors,
            "pulse_score": pulse_score,
        }

    @staticmethod
    def calculate_pulse_score(
        *,
        commits_30d: int,
        closed_issues_30d: int,
        merged_prs_30d: int,
        contributors: int,
        stars: int,
        forks: int,
    ) -> float:
        # Normalized weighted score (0..100-ish, capped) for simple comparison.
        score = (
            commits_30d * 1.5
            + closed_issues_30d * 1.0
            + merged_prs_30d * 2.0
            + contributors * 1.2
            + (stars ** 0.5) * 0.5
            + (forks ** 0.5) * 0.3
        )
        return round(min(score, 100.0), 2)
