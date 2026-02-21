"""
mongodb/project.py
MongoEngine document representing a PDF image-processing project.
"""

from datetime import datetime, timezone
import mongoengine as me


class Project(me.Document):
    """
    One project = one uploaded PDF.

    Status lifecycle:
      created → extracting_images → done_extraction
                → processing → completed
                             → partially_completed
                             → failed
    """

    STATUS_CHOICES = (
        "created",             # PDF uploaded, not yet processed
        "extracting_images",   # PDF→PNG conversion running
        "done_extraction",     # All pages extracted, Gemini not started yet
        "processing",          # Gemini calls in progress
        "partially_completed", # Some pages done, some failed
        "completed",           # All pages processed successfully
        "failed",              # Catastrophic failure
    )

    name   = me.StringField(required=True, max_length=255)
    prompt = me.StringField(required=True)

    # Relative path inside SHARED_FOLDER_PATH: "<project_id>/original.pdf"
    pdf_path = me.StringField(default="")

    status = me.StringField(choices=STATUS_CHOICES, default="created")

    # ── Image stats ───────────────────────────────────────────────
    total_images    = me.IntField(default=0)  # pages extracted from PDF
    total_completed = me.IntField(default=0)  # pages Gemini finished OK
    total_failed    = me.IntField(default=0)  # pages Gemini failed

    created_at = me.DateTimeField(default=lambda: datetime.now(timezone.utc))
    updated_at = me.DateTimeField(default=lambda: datetime.now(timezone.utc))

    meta = {
        "collection": "projects",
        "ordering": ["-created_at"],
        "indexes": ["status"],
    }

    def save(self, *args, **kwargs):
        self.updated_at = datetime.now(timezone.utc)
        return super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"Project({self.name}, {self.status})"
