import json
import uuid
from pathlib import Path

from app.config import settings
from app.schemas import JobResponse, JobSummary


jobs_store: dict[str, JobResponse] = {}


def _job_path(job_id: str) -> Path:
    return settings.jobs_dir / f"{job_id}.json"


def _save_job(job: JobResponse) -> None:
    jobs_store[job.job_id] = job
    _job_path(job.job_id).write_text(job.model_dump_json(indent=2), encoding="utf-8")


def _load_job(job_id: str) -> JobResponse | None:
    if job_id in jobs_store:
        return jobs_store[job_id]

    path = _job_path(job_id)
    if not path.exists():
        return None

    data = json.loads(path.read_text(encoding="utf-8"))
    job = JobResponse(**data)
    jobs_store[job_id] = job
    return job


def create_job(filenames: list[str], created_by: str) -> JobResponse:
    job = JobResponse(
        job_id=str(uuid.uuid4()),
        status="queued",
        files=filenames,
        created_by=created_by,
    )
    _save_job(job)
    return job


def get_job(job_id: str) -> JobResponse | None:
    return _load_job(job_id)


def mark_job_running(job_id: str) -> None:
    job = _load_job(job_id)
    if not job:
        return
    job.status = "running"
    _save_job(job)


def mark_job_finished(job_id: str, summary: dict[str, int]) -> None:
    job = _load_job(job_id)
    if not job:
        return
    job.status = "completed"
    job.summary = JobSummary(**summary)
    job.error = None
    _save_job(job)


def mark_job_failed(job_id: str, error: str) -> None:
    job = _load_job(job_id)
    if not job:
        return
    job.status = "failed"
    job.error = error
    _save_job(job)
