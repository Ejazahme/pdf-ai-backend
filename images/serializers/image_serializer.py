"""
images/serializers/image_serializer.py
DRF serializer for ImageResult MongoEngine documents.
"""

from rest_framework import serializers


class ImageResultSerializer(serializers.Serializer):
    """Serializer for ImageResult mongoengine documents."""

    id                = serializers.SerializerMethodField()
    project_id        = serializers.CharField()
    page_number       = serializers.IntegerField()
    image_path        = serializers.CharField()
    image_url         = serializers.SerializerMethodField()
    gemini_image_path = serializers.CharField()
    gemini_image_url  = serializers.SerializerMethodField()
    image_prompt      = serializers.CharField()
    status            = serializers.CharField()   # pending | generating | completed | failed
    error_message     = serializers.CharField()
    created_at        = serializers.DateTimeField()
    updated_at        = serializers.DateTimeField()

    def get_id(self, obj):
        return str(obj.id)

    def _build_image_url(self, project_id: str, image_path: str, request) -> str | None:
        """Turn a relative image_path into an absolute URL."""
        if not image_path or not project_id:
            return None
        rel = image_path.replace("\\", "/")
        prefix = f"{project_id}/"
        if rel.startswith(prefix):
            rel = rel[len(prefix):]
        url = f"/api/images/file/{project_id}/{rel}"
        return request.build_absolute_uri(url) if request else url

    def get_image_url(self, obj):
        """URL for the original extracted page image."""
        return self._build_image_url(obj.project_id, obj.image_path, self.context.get("request"))

    def get_gemini_image_url(self, obj):
        """URL for the AI-result image (mirrors image_url in simulation mode)."""
        return self._build_image_url(
            obj.project_id, obj.gemini_image_path, self.context.get("request")
        )
