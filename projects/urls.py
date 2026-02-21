"""
projects/urls.py
"""

from django.urls import path
from projects import views

urlpatterns = [
    path("", views.list_projects, name="project-list"),
    path("create/", views.create_project, name="project-create"),
    path("<str:project_id>/", views.get_project, name="project-detail"),
    path("<str:project_id>/retry/", views.retry_project, name="project-retry"),
]
