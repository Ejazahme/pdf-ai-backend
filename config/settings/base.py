"""
config/settings/base.py
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# -----------------------------------------------------------------------
# Paths
# -----------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent.parent  # backend/

# Load environment variables from config/env/.env.dev
load_dotenv(BASE_DIR / "config" / "env" / ".env.dev")

# -----------------------------------------------------------------------
# Security
# -----------------------------------------------------------------------
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "insecure-default-key")

ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost").split(",")

# -----------------------------------------------------------------------
# Application definition
# -----------------------------------------------------------------------
INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.staticfiles",
    # Third-party
    "rest_framework",
    "corsheaders",
    # Local apps
    "projects",
    "images",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "core.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
            ],
        },
    },
]

WSGI_APPLICATION = "core.wsgi.application"
ASGI_APPLICATION = "core.asgi.application"

# -----------------------------------------------------------------------
# MongoDB via mongoengine (no Django ORM migrations needed)
# -----------------------------------------------------------------------
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.dummy",
    }
}

MONGO_DB_URI = os.environ.get("MONGO_DB_URI", "mongodb://localhost:27017/")
MONGO_DB_NAME = os.environ.get("MONGO_DB_NAME", "mudassir_project_db")

# -----------------------------------------------------------------------
# REST Framework
# -----------------------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": [],
    "UNAUTHENTICATED_USER": None,
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "DEFAULT_PARSER_CLASSES": [
        "rest_framework.parsers.JSONParser",
        "rest_framework.parsers.MultiPartParser",
        "rest_framework.parsers.FormParser",
    ],
}

# -----------------------------------------------------------------------
# CORS
# -----------------------------------------------------------------------
CORS_ALLOWED_ORIGINS = os.environ.get(
    "CORS_ALLOWED_ORIGINS",
    "http://localhost:4200",
).split(",")

CORS_ALLOW_METHODS = [
    "GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS",
]

CORS_ALLOW_HEADERS = [
    "accept", "accept-encoding", "authorization", "content-type",
    "dnt", "origin", "user-agent", "x-csrftoken", "x-requested-with",
]

# -----------------------------------------------------------------------
# Internationalisation
# -----------------------------------------------------------------------
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# -----------------------------------------------------------------------
# Static & Media files
# -----------------------------------------------------------------------
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# -----------------------------------------------------------------------
# Shared storage (UUID-named project folders)
# -----------------------------------------------------------------------
SHARED_FOLDER_PATH = os.environ.get("SHARED_FOLDER_PATH", str(BASE_DIR / "shared_storage"))

# -----------------------------------------------------------------------
# Gemini AI
# -----------------------------------------------------------------------
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-1.5-flash")

# -----------------------------------------------------------------------
# PDF processing
# -----------------------------------------------------------------------
MAX_PDF_PAGES = int(os.environ.get("MAX_PDF_PAGES", 50))

# -----------------------------------------------------------------------
# Debug & dev flags
# -----------------------------------------------------------------------
DEBUG = True
SIMULATE_GEMINI = True   # Set to False and add GEMINI_API_KEY to .env.dev for real AI
CORS_ALLOW_ALL_ORIGINS = True

# -----------------------------------------------------------------------
# Logging
# -----------------------------------------------------------------------
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "[{levelname}] {asctime} {module}: {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "root": {"handlers": ["console"], "level": "INFO"},
    "loggers": {
        "django":         {"handlers": ["console"], "level": "INFO",    "propagate": False},
        "projects":       {"handlers": ["console"], "level": "DEBUG",   "propagate": False},
        "images":         {"handlers": ["console"], "level": "DEBUG",   "propagate": False},
        "mongodb":        {"handlers": ["console"], "level": "DEBUG",   "propagate": False},
        "pdf_processing": {"handlers": ["console"], "level": "DEBUG",   "propagate": False},
        "services":       {"handlers": ["console"], "level": "DEBUG",   "propagate": False},
        "pymongo":        {"handlers": ["console"], "level": "WARNING", "propagate": False},
        "mongoengine":    {"handlers": ["console"], "level": "WARNING", "propagate": False},
        "grpc":           {"handlers": ["console"], "level": "WARNING", "propagate": False},
    },
}
