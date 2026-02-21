"""
projects/views/project_views.py
API endpoints for project management.
"""

import logging

from rest_framework import status
from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import MultiPartParser, JSONParser
from rest_framework.response import Response

from mongodb.project import Project
from projects.serializers import ProjectSerializer, CreateProjectSerializer
from projects.repositories import get_all_projects, get_project_by_id
from projects.services.storage_service import save_pdf, cleanup_project_pages
from projects.services.job_scheduler import enqueue_project
from projects.services.processing_service import run_job_for_project

logger = logging.getLogger(__name__)


@api_view(["GET"])
def list_projects(request):
    """Return all projects ordered by newest first."""
    projects = get_all_projects()
    return Response(ProjectSerializer(projects, many=True).data)


@api_view(["POST"])
@parser_classes([MultiPartParser, JSONParser])
def create_project(request):
    """
    Create a project and immediately process it.

    multipart/form-data:
      name   (str)  : project name
      prompt (str)  : Gemini prompt
      file   (file) : a single PDF
    """
    serializer = CreateProjectSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    pdf_file = request.FILES.get("file")
    if pdf_file is None:
        return Response({"error": "A PDF file is required."}, status=status.HTTP_400_BAD_REQUEST)

    if not (pdf_file.name.lower().endswith(".pdf") or pdf_file.content_type == "application/pdf"):
        return Response({"error": "Only PDF files are accepted."}, status=status.HTTP_400_BAD_REQUEST)

    # 1. Create project record
    project = Project(
        name=serializer.validated_data["name"],
        prompt=serializer.validated_data["prompt"],
        status="created",
    )
    project.save()
    logger.info("Created project %s ('%s')", project.id, project.name)

    # 2. Save PDF to shared storage
    pdf_path = save_pdf(str(project.id), pdf_file)
    project.pdf_path = pdf_path
    project.save()

    # 3. Enqueue + run synchronously
    enqueue_project(str(project.id))
    run_job_for_project(str(project.id))

    project.reload()
    return Response(ProjectSerializer(project).data, status=status.HTTP_201_CREATED)


@api_view(["GET"])
def get_project(request, project_id: str):
    """Return a single project by its MongoDB ObjectId."""
    try:
        project = get_project_by_id(project_id)
    except Exception:
        return Response({"error": "Project not found."}, status=status.HTTP_404_NOT_FOUND)
    return Response(ProjectSerializer(project).data)


@api_view(["POST"])
def retry_project(request, project_id: str):
    """
    Retry processing for a project using the same prompt.

    Steps:
    1. Reset all ImageResult records for this project.
    2. Delete the extracted pages/ folder so extraction re-runs fresh.
    3. Reset project status to "created".
    4. Enqueue and run the job.
    """
    try:
        project = get_project_by_id(project_id)
    except Exception:
        return Response({"error": "Project not found."}, status=status.HTTP_404_NOT_FOUND)

    from images.repositories import delete_images_for_project
    delete_images_for_project(str(project_id))

    cleanup_project_pages(str(project_id))

    project.status          = "created"
    project.total_images    = 0
    project.total_completed = 0
    project.total_failed    = 0
    project.save()

    enqueue_project(str(project.id))
    run_job_for_project(str(project.id))

    project.reload()
    return Response(ProjectSerializer(project).data)
