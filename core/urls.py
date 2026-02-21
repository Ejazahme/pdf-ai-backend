"""
core/urls.py
Root URL configuration.
"""

from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Projects API
    path("api/projects/", include("projects.urls")),
    # Images API
    path("api/images/", include("images.urls")),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
