"""
core/db.py
Initialises the MongoEngine connection.  Called from core/apps.py so it runs
once when Django starts.
"""

import logging
import mongoengine
from django.conf import settings

logger = logging.getLogger(__name__)


def connect_mongodb() -> None:
    """Connect to MongoDB using settings from environment / settings file."""
    uri = settings.MONGO_DB_URI
    db_name = settings.MONGO_DB_NAME

    try:
        mongoengine.connect(db=db_name, host=uri, alias="default")
        logger.info("MongoDB connected to db: %s", db_name)
    except Exception as exc:
        logger.error("MongoDB connection failed: %s", exc)
        raise
