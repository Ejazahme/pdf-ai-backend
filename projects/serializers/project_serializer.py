"""
projects/serializers/project_serializer.py
DRF serializers for Project MongoEngine documents.
"""

from rest_framework import serializers


class ProjectSerializer(serializers.Serializer):
    """Read serializer for Project mongoengine documents."""

    id              = serializers.SerializerMethodField()
    name            = serializers.CharField(max_length=255)
    prompt          = serializers.CharField()
    pdf_path        = serializers.CharField(read_only=True)
    status          = serializers.CharField(read_only=True)
    total_images    = serializers.IntegerField(read_only=True)
    total_completed = serializers.IntegerField(read_only=True)
    total_failed    = serializers.IntegerField(read_only=True)
    created_at      = serializers.DateTimeField(read_only=True)
    updated_at      = serializers.DateTimeField(read_only=True)

    def get_id(self, obj):
        return str(obj.id)


class CreateProjectSerializer(serializers.Serializer):
    """Input for creating a new project (name + prompt; PDF via FILES)."""
    name   = serializers.CharField(max_length=255)
    prompt = serializers.CharField()
