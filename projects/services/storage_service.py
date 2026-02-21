"""
projects/services/storage_service.py
Manages the shared folder where uploaded PDFs and extracted images are stored.

Layout:
  SHARED_FOLDER_PATH/
    <project_id>/
      original.pdf          ← the uploaded file
      original_pages/
        <image_id>.png        ← one per extracted PDF page, named by MongoDB ObjectId
      ai_pages/
        <image_id>.png        ← AI-generated result, same ID as its original
"""

import logging
import os
import shutil
from pathlib import Path

from django.conf import settings

logger = logging.getLogger(__name__)


def get_project_dir(project_id: str) -> str:
    """Return (and create) the absolute directory for a project."""
    folder = os.path.join(settings.SHARED_FOLDER_PATH, str(project_id))
    Path(folder).mkdir(parents=True, exist_ok=True)
    return folder


def get_original_pages_dir(project_id: str) -> str:
    """Return (and create) the original_pages/ directory for a project."""
    d = os.path.join(get_project_dir(project_id), "original_pages")
    Path(d).mkdir(parents=True, exist_ok=True)
    return d


def get_ai_pages_dir(project_id: str) -> str:
    """Return (and create) the ai_pages/ directory for a project."""
    d = os.path.join(get_project_dir(project_id), "ai_pages")
    Path(d).mkdir(parents=True, exist_ok=True)
    return d


def save_pdf(project_id: str, file_obj) -> str:
    """
    Save the uploaded PDF to <project_id>/original.pdf.

    Returns the *relative* path (relative to SHARED_FOLDER_PATH) suitable
    for storing in Project.pdf_path.
    """
    folder = get_project_dir(project_id)
    dest_abs = os.path.join(folder, "original.pdf")

    with open(dest_abs, "wb") as dest:
        for chunk in file_obj.chunks():
            dest.write(chunk)

    rel = os.path.relpath(dest_abs, settings.SHARED_FOLDER_PATH).replace("\\", "/")
    logger.debug("Saved PDF → %s", dest_abs)
    return rel


def cleanup_project_pages(project_id: str) -> None:
    """Remove original_pages/ and ai_pages/ sub-folders (keep original PDF for retry)."""
    for sub in ("original_pages", "ai_pages", "pages"):  # 'pages' = legacy cleanup
        d = os.path.join(settings.SHARED_FOLDER_PATH, str(project_id), sub)
        if os.path.exists(d):
            shutil.rmtree(d)
    logger.info("Cleaned page folders for project %s", project_id)


def cleanup_project(project_id: str) -> None:
    """Delete the entire project folder including the PDF."""
    folder = os.path.join(settings.SHARED_FOLDER_PATH, str(project_id))
    if os.path.exists(folder):
        shutil.rmtree(folder)
        logger.info("Deleted project folder %s", project_id)
