"""
mongodb/processing_job.py
MongoEngine document representing a PDF processing job in the queue.
"""

from datetime import datetime, timezone
import mongoengine as me


class ProcessingJob(me.Document):
    """
    One job per project upload / retry.

    Status lifecycle:  queued → running → done
                                        → failed
    """

    STATUS_CHOICES = ("queued", "running", "done", "failed")

    job_id     = me.StringField(required=True, unique=True)
    project_id = me.StringField(required=True)

    status    = me.StringField(choices=STATUS_CHOICES, default="queued")
    locked_at = me.DateTimeField(null=True)
    worker_id = me.StringField(default="")

    created_at = me.DateTimeField(default=lambda: datetime.now(timezone.utc))
    updated_at = me.DateTimeField(default=lambda: datetime.now(timezone.utc))

    meta = {
        "collection": "processing_jobs",
        "ordering": ["created_at"],
        "indexes": ["status", "project_id", "job_id"],
    }

    def save(self, *args, **kwargs):
        self.updated_at = datetime.now(timezone.utc)
        return super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"ProcessingJob({self.job_id}, project={self.project_id}, {self.status})"
