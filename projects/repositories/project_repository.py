"""
projects/repositories/project_repository.py
All database access for Project documents lives here.
"""

from mongodb.project import Project


def get_all_projects():
    """Return all projects ordered by newest first."""
    return Project.objects.all()


def get_project_by_id(project_id: str) -> Project:
    """Return a single Project by its MongoDB ObjectId. Raises DoesNotExist if not found."""
    return Project.objects.get(id=project_id)
