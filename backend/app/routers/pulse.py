from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Repository, MetricSnapshot
from ..schemas import PulseRequest, SnapshotOut, Metrics, HistoryOut
from ..services.github_client import GitHubClient, GitHubClientError
from ..services.circuit_breaker import CircuitBreakerOpenError

router = APIRouter(prefix="/api", tags=["pulse"])

github_client = GitHubClient()


def _snapshot_to_out(repo: Repository, snap: MetricSnapshot) -> SnapshotOut:
    return SnapshotOut(
        id=snap.id,
        full_name=repo.full_name,
        html_url=repo.html_url,
        description=repo.description,
        metrics=Metrics(
            stars=snap.stars,
            forks=snap.forks,
            open_issues=snap.open_issues,
            watchers=snap.watchers,
            commits_30d=snap.commits_30d,
            closed_issues_30d=snap.closed_issues_30d,
            merged_prs_30d=snap.merged_prs_30d,
            contributors=snap.contributors,
            pulse_score=snap.pulse_score,
        ),
        source=snap.source,
        fetched_at=snap.fetched_at,
    )


@router.post("/pulse", response_model=SnapshotOut)
def collect_pulse(payload: PulseRequest, db: Session = Depends(get_db)):
    owner = payload.owner.strip()
    repo_name = payload.repo.strip()
    full_name = f"{owner}/{repo_name}"

    try:
        data = github_client.fetch_repo_metrics(owner, repo_name)
        source = "live"
    except (GitHubClientError, CircuitBreakerOpenError) as e:
        # fallback to latest cached snapshot
        repo = db.query(Repository).filter(Repository.full_name.ilike(full_name)).first()
        if not repo:
            raise HTTPException(status_code=503, detail=f"GitHub unavailable and no cache: {e}")
        latest = (
            db.query(MetricSnapshot)
            .filter(MetricSnapshot.repository_id == repo.id)
            .order_by(MetricSnapshot.fetched_at.desc())
            .first()
        )
        if not latest:
            raise HTTPException(status_code=503, detail=f"GitHub unavailable and no cache: {e}")
        cached = _snapshot_to_out(repo, latest)
        cached.source = "cache"
        return cached

    repo = db.query(Repository).filter(Repository.full_name == data["full_name"]).first()
    if not repo:
        repo = Repository(
            owner=data["owner"],
            name=data["name"],
            full_name=data["full_name"],
            html_url=data["html_url"],
            description=data["description"],
        )
        db.add(repo)
        db.flush()
    else:
        repo.description = data["description"]
        repo.html_url = data["html_url"]

    snap = MetricSnapshot(
        repository_id=repo.id,
        stars=data["stars"],
        forks=data["forks"],
        open_issues=data["open_issues"],
        watchers=data["watchers"],
        commits_30d=data["commits_30d"],
        closed_issues_30d=data["closed_issues_30d"],
        merged_prs_30d=data["merged_prs_30d"],
        contributors=data["contributors"],
        pulse_score=data["pulse_score"],
        source=source,
        fetched_at=datetime.utcnow(),
    )
    db.add(snap)
    db.commit()
    db.refresh(snap)
    db.refresh(repo)
    return _snapshot_to_out(repo, snap)


@router.get("/pulse/{owner}/{repo}", response_model=HistoryOut)
def get_pulse(owner: str, repo: str, db: Session = Depends(get_db)):
    full_name = f"{owner}/{repo}"
    repository = db.query(Repository).filter(Repository.full_name.ilike(full_name)).first()
    if not repository:
        raise HTTPException(status_code=404, detail="Repository not found. Collect pulse first.")

    snaps = (
        db.query(MetricSnapshot)
        .filter(MetricSnapshot.repository_id == repository.id)
        .order_by(MetricSnapshot.fetched_at.desc())
        .limit(30)
        .all()
    )
    history = [_snapshot_to_out(repository, s) for s in snaps]
    return HistoryOut(repository=repository.full_name, latest=history[0] if history else None, history=history)


@router.get("/snapshots", response_model=list[SnapshotOut])
def list_snapshots(limit: int = 20, db: Session = Depends(get_db)):
    snaps = db.query(MetricSnapshot).order_by(MetricSnapshot.fetched_at.desc()).limit(min(limit, 100)).all()
    result = []
    for s in snaps:
        repo = db.query(Repository).filter(Repository.id == s.repository_id).first()
        if repo:
            result.append(_snapshot_to_out(repo, s))
    return result
