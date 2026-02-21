"""
pdf_processing/pdf_service.py
Converts uploaded PDF files into individual PNG images using PyMuPDF.
"""

import logging
import os
from pathlib import Path
from typing import List

logger = logging.getLogger(__name__)


def pdf_to_images(pdf_path: str, output_dir: str) -> List[str]:
    """
    Convert a PDF into a list of PNG image paths.

    Images are saved as page_001.png, page_002.png, etc.

    Args:
        pdf_path:   Absolute path to the source PDF.
        output_dir: Directory where page images will be saved.

    Returns:
        List of absolute paths to generated PNG files, in page order.
    """
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    try:
        import fitz  # PyMuPDF

        doc = fitz.open(pdf_path)
        image_paths: List[str] = []

        for i, page in enumerate(doc, start=1):
            # Render at 150 DPI  (matrix scale = 150/72)
            mat = fitz.Matrix(150 / 72, 150 / 72)
            pix = page.get_pixmap(matrix=mat, alpha=False)
            out_path = os.path.join(output_dir, f"page_{i:03d}.png")
            pix.save(out_path)
            image_paths.append(out_path)
            logger.debug("PyMuPDF: page %d saved → %s", i, out_path)

        doc.close()
        logger.info("PyMuPDF: extracted %d pages from %s", len(image_paths), pdf_path)
        return image_paths

    except Exception as exc:
        logger.error("PyMuPDF failed (%s)", exc)
        raise
