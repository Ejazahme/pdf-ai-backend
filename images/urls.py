"""
images/urls.py
"""

from django.urls import path, re_path
from images import views

urlpatterns = [
    path("project/<str:project_id>/", views.list_images_for_project, name="images-for-project"),
    path("project/<str:project_id>/download-pdf/", views.download_project_pdf, name="download-project-pdf"),
    path("<str:image_id>/detail/", views.get_image_detail, name="image-detail"),
    path("<str:image_id>/retry/", views.retry_image, name="image-retry"),
    re_path(
        r"^file/(?P<project_id>[^/]+)/(?P<image_rel_path>.+)$",
        views.serve_image_file,
        name="serve-image-file",
    ),
]
