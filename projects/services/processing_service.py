"""
projects/services/processing_service.py

Full pipeline for one project (one PDF):

  Phase 1 – Extraction  : PDF → per-page PNG files
                           Creates ImageResult rows with status="pending"
                           Project goes:  extracting_images → done_extraction

  Phase 2 – Gemini       : For every non-completed image, call Gemini AI
                           ImageResult: pending → generating → completed|failed
                           Project goes:  processing → completed|partially_completed|failed

Resume safety
-------------
  Phase 1 is idempotent: if images already exist in DB we skip re-extraction.
  Phase 2 only processes images whose status is NOT "completed".
"""

import logging
import os
import shutil
import uuid
from pathlib import Path

from django.conf import settings

from pdf_processing.pdf_service import pdf_to_images
from images.services.gemini_service import analyse_image
from projects.services.job_scheduler import (
    ProcessingJob,
    claim_next_job,
    complete_job,
    fail_job,
)

logger = logging.getLogger(__name__)

_WORKER_ID = str(uuid.uuid4())[:8]


# ─── Entry points ─────────────────────────────────────────────────────────────

def run_next_job() -> bool:
    """
    Try to claim and execute the next queued job.
    Returns True if a job was processed, False if the queue was empty.
    """
    job = claim_next_job(_WORKER_ID)
    if job is None:
        return False
    _execute_job(job)
    return True


def run_job_for_project(project_id: str) -> None:
    """
    Directly run the pipeline for a specific project (used synchronously
    right after a PDF upload so the user gets a result inline).
    """
    job = ProcessingJob.objects(
        project_id=project_id,
        status__in=["queued", "running"],
    ).first()
    if job is None:
        logger.error("No job found for project %s", project_id)
        return
    if job.status == "queued":
        from datetime import datetime, timezone
        job.status = "running"
        job.worker_id = _WORKER_ID
        job.locked_at = datetime.now(timezone.utc)
        job.save()
    _execute_job(job)


# ─── Internal pipeline ────────────────────────────────────────────────────────

def _execute_job(job: ProcessingJob) -> None:
    from mongodb.image_result import ImageResult
    from mongodb.project import Project

    try:
        project = Project.objects.get(id=job.project_id)
    except Exception as exc:
        logger.error("Project %s not found: %s", job.project_id, exc)
        fail_job(job, str(exc))
        return

    project_dir         = os.path.join(settings.SHARED_FOLDER_PATH, str(project.id))
    pdf_abs             = os.path.join(settings.SHARED_FOLDER_PATH, project.pdf_path)
    tmp_pages_dir       = os.path.join(project_dir, "_tmp_pages")
    original_pages_dir  = os.path.join(project_dir, "original_pages")
    ai_pages_dir        = os.path.join(project_dir, "ai_pages")

    # ── Phase 1: Extract images ───────────────────────────────────────────────
    if project.status not in ("done_extraction", "processing", "partially_completed", "completed"):
        try:
            project.status = "extracting_images"
            project.save()

            # Extract pages to a temp folder first (we don't know image IDs yet)
            Path(tmp_pages_dir).mkdir(parents=True, exist_ok=True)
            Path(original_pages_dir).mkdir(parents=True, exist_ok=True)
            Path(ai_pages_dir).mkdir(parents=True, exist_ok=True)

            image_paths = pdf_to_images(pdf_abs, tmp_pages_dir)
            if not image_paths:
                raise RuntimeError("No pages extracted from PDF")

            existing_pages = {
                r.page_number
                for r in ImageResult.objects(project_id=str(project.id)).only("page_number")
            }

            for page_num, tmp_abs_path in enumerate(image_paths, start=1):
                if page_num not in existing_pages:
                    # Create the DB record first to obtain a MongoDB ObjectId
                    record = ImageResult(
                        project_id=str(project.id),
                        page_number=page_num,
                        image_path="",          # filled in below
                        image_prompt=project.prompt,
                        status="pending",
                    )
                    record.save()
                    image_id = str(record.id)

                    # Move temp file → original_pages/<image_id>.png
                    dest_abs = os.path.join(original_pages_dir, f"{image_id}.png")
                    shutil.move(tmp_abs_path, dest_abs)

                    rel = os.path.relpath(dest_abs, settings.SHARED_FOLDER_PATH).replace("\\", "/")
                    record.image_path = rel
                    record.save()

            # Clean up temp dir (any leftover files for already-existing pages)
            if os.path.exists(tmp_pages_dir):
                shutil.rmtree(tmp_pages_dir)

            project.total_images = len(image_paths)
            project.status = "done_extraction"
            project.save()
            logger.info("Extracted %d pages for project %s", len(image_paths), project.id)

        except Exception as exc:
            logger.exception("Image extraction failed for project %s", project.id)
            project.status = "failed"
            project.save()
            fail_job(job, str(exc))
            return

    # ── Phase 2: Gemini processing ────────────────────────────────────────────
    project.status = "processing"
    project.save()

    pending_images = ImageResult.objects(
        project_id=str(project.id),
        status__in=["pending", "generating"],
    ).order_by("page_number")

    for image_result in pending_images:
        abs_path = os.path.join(settings.SHARED_FOLDER_PATH, image_result.image_path)

        image_result.status = "generating"
        image_result.save()

        prompt_to_use = image_result.image_prompt or project.prompt
        gemini_text = analyse_image(abs_path, prompt_to_use)

        if gemini_text.startswith("[ERROR]"):
            image_result.status = "failed"
            image_result.error_message = gemini_text
        else:
            image_result.status = "completed"
            if getattr(settings, "SIMULATE_GEMINI", False):
                # Copy original → ai_pages/<image_id>.png  (simulate an AI-produced image)
                image_id = str(image_result.id)
                ai_dest = os.path.join(ai_pages_dir, f"{image_id}.png")
                shutil.copy2(
                    os.path.join(settings.SHARED_FOLDER_PATH, image_result.image_path),
                    ai_dest,
                )
                rel_ai = os.path.relpath(ai_dest, settings.SHARED_FOLDER_PATH).replace("\\", "/")
                image_result.gemini_image_path = rel_ai
            image_result.error_message = ""

        image_result.save()
        logger.info("Page %d → %s", image_result.page_number, image_result.status)

    # ── Final stats & project status ──────────────────────────────────────────
    project.reload()
    total_completed = ImageResult.objects(project_id=str(project.id), status="completed").count()
    total_failed    = ImageResult.objects(project_id=str(project.id), status="failed").count()

    project.total_completed = total_completed
    project.total_failed    = total_failed

    if total_failed == 0:
        project.status = "completed"
    elif total_completed == 0:
        project.status = "failed"
    else:
        project.status = "partially_completed"

    project.save()
    complete_job(job)
    logger.info(
        "Project %s finished: %s  (done=%d, failed=%d)",
        project.id, project.status, total_completed, total_failed,
    )
