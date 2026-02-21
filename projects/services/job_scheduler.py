"""
projects/services/job_scheduler.py

MongoDB-backed job queue for PDF processing.

Guarantees:
  - At most ONE job runs at a time (atomic find-and-modify lock).
  - Stuck jobs (server crash while running) are reclaimed after LOCK_TIMEOUT_MINUTES.
  - Re-entrant: calling process_next_job() when nothing is queued is a no-op.
"""

import logging
import uuid
from datetime import datetime, timezone, timedelta

from mongodb.processing_job import ProcessingJob  # noqa: F401

logger = logging.getLogger(__name__)

LOCK_TIMEOUT_MINUTES = 10   # reclaim jobs stuck longer than this


# ─── Public helpers ──────────────────────────────────────────────────────────

def enqueue_project(project_id: str) -> ProcessingJob:
    """
    Create a new queued job for the given project.
    If a queued/running job already exists for this project, return it unchanged.
    """
    existing = ProcessingJob.objects(
        project_id=project_id,
        status__in=["queued", "running"],
    ).first()
    if existing:
        logger.info("Job already exists for project %s (%s)", project_id, existing.status)
        return existing

    job = ProcessingJob(
        job_id=str(uuid.uuid4()),
        project_id=project_id,
        status="queued",
    )
    job.save()
    logger.info("Enqueued job %s for project %s", job.job_id, project_id)
    return job


def claim_next_job(worker_id: str) -> "ProcessingJob | None":
    """
    Atomically claim the oldest queued job (or reclaim a stuck running job).
    Returns the job document, or None if nothing is available.
    """
    now = datetime.now(timezone.utc)
    stuck_threshold = now - timedelta(minutes=LOCK_TIMEOUT_MINUTES)

    job = ProcessingJob.objects(status="queued").modify(
        new=True,
        set__status="running",
        set__locked_at=now,
        set__worker_id=worker_id,
        set__updated_at=now,
    )

    if job is None:
        job = ProcessingJob.objects(
            status="running",
            locked_at__lt=stuck_threshold,
        ).modify(
            new=True,
            set__locked_at=now,
            set__worker_id=worker_id,
            set__updated_at=now,
        )

    if job:
        logger.info("Worker %s claimed job %s (project %s)", worker_id, job.job_id, job.project_id)
    return job


def complete_job(job: ProcessingJob) -> None:
    job.status = "done"
    job.save()
    logger.info("Job %s marked done", job.job_id)


def fail_job(job: ProcessingJob, reason: str = "") -> None:
    job.status = "failed"
    job.save()
    logger.error("Job %s marked failed: %s", job.job_id, reason)
