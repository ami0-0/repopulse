from datetime import datetime
from pydantic import BaseModel, Field


class PulseRequest(BaseModel):
    owner: str = Field(..., min_length=1, max_length=100, examples=["microsoft"])
    repo: str = Field(..., min_length=1, max_length=100, examples=["vscode"])


class Metrics(BaseModel):
    stars: int
    forks: int
    open_issues: int
    watchers: int
    commits_30d: int
    closed_issues_30d: int
    merged_prs_30d: int
    contributors: int
    pulse_score: float


class SnapshotOut(BaseModel):
    id: int
    full_name: str
    html_url: str
    description: str | None
    metrics: Metrics
    source: str
    fetched_at: datetime


class HistoryOut(BaseModel):
    repository: str
    latest: SnapshotOut | None
    history: list[SnapshotOut]


class HealthOut(BaseModel):
    status: str
    service: str
    time: datetime
