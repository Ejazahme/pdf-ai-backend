"""
images/repositories/image_repository.py
All database access for ImageResult documents lives here.
Views and services should call these functions instead of querying MongoEngine directly.
"""

from mongodb.image_result import ImageResult


def get_images_for_project(project_id: str):
    """Return all ImageResult records for a project, ordered by page number."""
    return ImageResult.objects(project_id=str(project_id))


def get_image_by_id(image_id: str) -> ImageResult:
    """Return a single ImageResult by its MongoDB ObjectId. Raises DoesNotExist if not found."""
    return ImageResult.objects.get(id=image_id)


def delete_images_for_project(project_id: str) -> int:
    """Delete all ImageResult records for a project. Returns the number deleted."""
    return ImageResult.objects(project_id=str(project_id)).delete()


def count_images_by_status(project_id: str, status: str) -> int:
    """Count ImageResult records for a project filtered by status."""
    return ImageResult.objects(project_id=str(project_id), status=status).count()


def get_pending_images(project_id: str):
    """Return images that still need Gemini processing (pending or stuck in generating)."""
    return ImageResult.objects(
        project_id=str(project_id),
        status__in=["pending", "generating"],
    ).order_by("page_number")
