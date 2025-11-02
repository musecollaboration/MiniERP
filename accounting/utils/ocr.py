from __future__ import annotations

import re
from decimal import Decimal
from pathlib import Path
import pytesseract
from pdf2image import convert_from_path
from PIL import Image


def extract_text(file_path: Path, tmp_dir: Path) -> str:
    """Extract text from an image or PDF using Tesseract."""

    if file_path.suffix.lower() == ".pdf":
        images = convert_from_path(str(file_path), output_folder=str(tmp_dir), fmt="png")
        return "\n".join(_image_to_text(image) for image in images)

    with Image.open(file_path) as image:
        return _image_to_text(image)


def _image_to_text(image: Image.Image) -> str:
    return pytesseract.image_to_string(image, lang="eng+rus")


def extract_amount(text: str) -> Decimal | None:
    """Find the first monetary amount in text."""

    pattern = re.compile(r"(\d+[\s\d]*[\.,]\d{2})")
    match = pattern.search(text.replace("\xa0", " "))
    if not match:
        return None
    amount_str = match.group(1).replace(" ", "").replace(",", ".")
    return Decimal(amount_str)


def extract_counterparty(text: str) -> str | None:
    """Heuristic to find counterparty name."""

    for line in text.splitlines():
        if "ООО" in line or "ИП" in line or "LLC" in line.upper():
            cleaned = line.strip().strip(":")
            if cleaned:
                return cleaned
    return None
