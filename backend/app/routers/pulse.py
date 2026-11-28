
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Repository, MetricSnapshot
from ..schemas import PulseRequest, SnapshotOut, Metrics, HistoryOut

router = APIRouter(prefix="/api", tags=["pulse"])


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
