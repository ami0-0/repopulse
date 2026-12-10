from app.services.github_client import GitHubClient


def test_calculate_pulse_score_basic():
    score = GitHubClient.calculate_pulse_score(
        commits_30d=10,
        closed_issues_30d=5,
        merged_prs_30d=3,
        contributors=4,
        stars=100,
        forks=20,
    )
    # 10*1.5 + 5*1 + 3*2 + 4*1.2 + sqrt(100)*0.5 + sqrt(20)*0.3
    # 15 + 5 + 6 + 4.8 + 5 + 1.3416 = 37.1416
    assert 37.0 < score < 38.0


def test_calculate_pulse_score_capped_at_100():
    score = GitHubClient.calculate_pulse_score(
        commits_30d=1000,
        closed_issues_30d=1000,
        merged_prs_30d=1000,
        contributors=1000,
        stars=100000,
        forks=100000,
    )
    assert score == 100.0
