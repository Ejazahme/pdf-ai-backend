"""
mongodb/image_result.py
MongoEngine document representing a single extracted PDF page processed by Gemini.
"""

from datetime import datetime, timezone
import mongoengine as me


class ImageResult(me.Document):
    """
    One record per extracted page from the project PDF.

    Status lifecycle:  pending → generating → completed
                                            → failed
    """

    STATUS_CHOICES = (
        "pending",    # Extracted, waiting for Gemini
        "generating", # Gemini call in progress
        "completed",  # Gemini responded OK
        "failed",     # Gemini call failed
    )

    project_id  = me.StringField(required=True)  # str of Project ObjectId
    page_number = me.IntField(required=True)      # 1-based page index

    # Relative path inside SHARED_FOLDER_PATH: "<project_id>/pages/page_001.png"
    image_path = me.StringField(required=True)

    # AI-result image path (simulation: mirrors image_path; production: future use)
    gemini_image_path = me.StringField(default="")

    # The prompt used for this specific image (defaults to project prompt, can be overridden on retry)
    image_prompt  = me.StringField(default="")
    status        = me.StringField(choices=STATUS_CHOICES, default="pending")
    error_message = me.StringField(default="")

    created_at = me.DateTimeField(default=lambda: datetime.now(timezone.utc))
    updated_at = me.DateTimeField(default=lambda: datetime.now(timezone.utc))

    meta = {
        "collection": "image_results",
        "ordering": ["project_id", "page_number"],
        "indexes": ["project_id", "status"],
        "strict": False,  # ignore unknown fields left by old schema versions
    }

    def save(self, *args, **kwargs):
        self.updated_at = datetime.now(timezone.utc)
        return super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"ImageResult(project={self.project_id} p{self.page_number} – {self.status})"
