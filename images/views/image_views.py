"""
images/views/image_views.py
API endpoints for image results.
push env file
"""

import io
import logging
import os

from django.conf import settings
from django.http import FileResponse, Http404
from PIL import Image
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from mongodb.image_result import ImageResult
from images.serializers import ImageResultSerializer
from images.repositories import (
    get_images_for_project,
    get_image_by_id,
    count_images_by_status,
)
from images.services import analyse_image

logger = logging.getLogger(__name__)


@api_view(["GET"])
def list_images_for_project(request, project_id: str):
    """Return all ImageResult records for a given project, ordered by page number."""
    results = get_images_for_project(project_id)
    data = ImageResultSerializer(results, many=True, context={"request": request}).data
    return Response(data)


@api_view(["GET"])
def get_image_detail(request, image_id: str):
    """Return a single ImageResult by its MongoDB ObjectId."""
    try:
        result = get_image_by_id(image_id)
    except Exception:
        return Response({"error": "Image result not found."}, status=status.HTTP_404_NOT_FOUND)
    return Response(ImageResultSerializer(result, context={"request": request}).data)


@api_view(["POST"])
def retry_image(request, image_id: str):
    """
    Retry a single image with an optional new prompt.

    Body (JSON, optional):
      { "prompt": "new prompt text" }

    Steps:
    1. Optionally save a new prompt on this image record.
    2. Reset this ImageResult to "generating".
    3. Call Gemini for just this one image.
    4. Recompute and save project counters / status.
    """
    from mongodb.project import Project

    try:
        image = get_image_by_id(image_id)
    except Exception:
        return Response({"error": "Image not found."}, status=status.HTTP_404_NOT_FOUND)

    try:
        project = Project.objects.get(id=image.project_id)
    except Exception:
        return Response({"error": "Project not found."}, status=status.HTTP_404_NOT_FOUND)

    # Save a new per-image prompt if supplied
    new_prompt = (request.data.get("prompt") or "").strip()
    if new_prompt:
        image.image_prompt = new_prompt

    # Reset this image
    image.status = "generating"
    image.error_message = ""
    image.gemini_image_path = ""
    image.save()

    # Run Gemini using this image's own prompt
    abs_path = os.path.join(settings.SHARED_FOLDER_PATH, image.image_path)
    prompt_to_use = image.image_prompt or project.prompt
    gemini_text = analyse_image(abs_path, prompt_to_use)

    if gemini_text.startswith("[ERROR]"):
        image.status = "failed"
        image.error_message = gemini_text
    else:
        image.status = "completed"
        if getattr(settings, "SIMULATE_GEMINI", False):
            # Overwrite (or create) ai_pages/<image_id>.png with the original
            import shutil
            from pathlib import Path
            image_id = str(image.id)
            ai_pages_dir = os.path.join(
                settings.SHARED_FOLDER_PATH, image.project_id, "ai_pages"
            )
            Path(ai_pages_dir).mkdir(parents=True, exist_ok=True)
            ai_dest = os.path.join(ai_pages_dir, f"{image_id}.png")
            shutil.copy2(
                os.path.join(settings.SHARED_FOLDER_PATH, image.image_path),
                ai_dest,
            )
            rel_ai = os.path.relpath(ai_dest, settings.SHARED_FOLDER_PATH).replace("\\", "/")
            image.gemini_image_path = rel_ai
        image.error_message = ""

    image.save()

    # Recompute project counters
    total_completed = count_images_by_status(str(project.id), "completed")
    total_failed    = count_images_by_status(str(project.id), "failed")
    project.total_completed = total_completed
    project.total_failed    = total_failed

    if total_failed == 0:
        project.status = "completed"
    elif total_completed == 0:
        project.status = "failed"
    else:
        project.status = "partially_completed"

    project.save()

    return Response(ImageResultSerializer(image, context={"request": request}).data)


@api_view(["GET"])
def download_project_pdf(request, project_id: str):
    """
    Build a single PDF from all completed AI-generated images for a project
    (ordered by page number) and return it as a file download.
    """
    from images.repositories import get_images_for_project

    all_images = get_images_for_project(project_id)
    completed = [
        img for img in all_images
        if img.status == "completed" and img.gemini_image_path
    ]
    completed.sort(key=lambda img: img.page_number)

    if not completed:
        return Response(
            {"error": "No completed AI images found for this project."},
            status=status.HTTP_404_NOT_FOUND,
        )

    pil_images = []
    for img in completed:
        abs_path = os.path.join(settings.SHARED_FOLDER_PATH, img.gemini_image_path)
        if os.path.exists(abs_path):
            pil_images.append(Image.open(abs_path).convert("RGB"))

    if not pil_images:
        return Response(
            {"error": "Image files not found on disk."},
            status=status.HTTP_404_NOT_FOUND,
        )

    buffer = io.BytesIO()
    pil_images[0].save(
        buffer,
        format="PDF",
        save_all=True,
        append_images=pil_images[1:],
        resolution=150,
    )
    buffer.seek(0)

    logger.info(
        "Generated PDF for project %s with %d pages", project_id, len(pil_images)
    )
    return FileResponse(
        buffer,
        as_attachment=True,
        filename=f"ai-results-{project_id[:8]}.pdf",
        content_type="application/pdf",
    )


@api_view(["GET"])
def serve_image_file(request, project_id: str, image_rel_path: str):
    """
    Stream the actual image file stored in shared storage.
    URL: /api/images/file/<project_id>/<image_rel_path>
    """
    abs_path = os.path.join(settings.SHARED_FOLDER_PATH, project_id, image_rel_path)
    if not os.path.exists(abs_path):
        raise Http404("Image file not found.")
    return FileResponse(open(abs_path, "rb"), content_type="image/png")
