"""
images/services/gemini_service.py
Handles all communication with Google Gemini AI for image analysis.
Set SIMULATE_GEMINI = True in your settings to skip real API calls.
"""

import logging
import base64
import os
import time
from pathlib import Path

from django.conf import settings

logger = logging.getLogger(__name__)


def _simulate_analysis(image_path: str, prompt: str) -> str:
    """Return a canned response so the full pipeline works without an API key."""
    filename = os.path.basename(image_path)
    time.sleep(0.15)   # tiny delay so status transitions are visible
    return (
        f"[SIMULATION] AI image generation for '{filename}' completed.\n\n"
        f"Prompt: {prompt[:300]}\n\n"
        "This is a simulated Gemini response. "
        "Set SIMULATE_GEMINI = False in dev.py (and add your GEMINI_API_KEY) "
        "to get real AI results."
    )


def _get_model():
    """Configure and return a Gemini GenerativeModel."""
    import google.generativeai as genai
    genai.configure(api_key=settings.GEMINI_API_KEY)
    return genai.GenerativeModel(settings.GEMINI_MODEL)


def analyse_image(image_path: str, prompt: str) -> str:
    """
    Send a single image to Gemini with the given prompt.

    Args:
        image_path: Absolute path to the image file (PNG, JPEG, etc.)
        prompt:     The instruction text to send alongside the image.

    Returns:
        The text response from Gemini, or an error string prefixed with "[ERROR]".
    """
    path = Path(image_path)
    if not path.exists():
        logger.error("Image not found: %s", image_path)
        return f"[ERROR] Image file not found: {image_path}"

    # ── Simulation mode ───────────────────────────────────────────────────────
    if getattr(settings, "SIMULATE_GEMINI", False):
        logger.info("[SIM] Skipping Gemini API for %s", path.name)
        return _simulate_analysis(image_path, prompt)

    # ── Real Gemini API call ──────────────────────────────────────────────────
    try:
        model = _get_model()

        with open(path, "rb") as f:
            image_data = f.read()

        encoded = base64.b64encode(image_data).decode("utf-8")

        suffix = path.suffix.lower()
        mime_map = {
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png": "image/png",
            ".webp": "image/webp",
            ".gif": "image/gif",
        }
        mime_type = mime_map.get(suffix, "image/png")

        image_part = {
            "inline_data": {
                "mime_type": mime_type,
                "data": encoded,
            }
        }

        response = model.generate_content([image_part, prompt])
        return response.text

    except Exception as exc:
        logger.exception("Gemini analysis failed for %s: %s", image_path, exc)
        return f"[ERROR] {exc}"
