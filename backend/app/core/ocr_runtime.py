"""Locate the installed OCR executable and optional project language data."""

import os
import shutil
from pathlib import Path


LOCAL_TESSDATA = Path(__file__).resolve().parents[2] / ".ocr" / "tessdata"
DEFAULT_OCR_LANGUAGES = ("vie", "eng")


def tesseract_command(configured: str = "tesseract") -> str:
    if configured != "tesseract" or os.name != "nt":
        return configured
    if in_path := shutil.which(configured):
        return in_path
    for key in ("ProgramFiles", "ProgramFiles(x86)"):
        root = os.environ.get(key)
        if root:
            candidate = Path(root) / "Tesseract-OCR" / "tesseract.exe"
            if candidate.is_file():
                return str(candidate)
    return configured


def tessdata_dir(configured: str | None) -> str | None:
    if configured:
        return configured
    if all((LOCAL_TESSDATA / f"{lang}.traineddata").is_file() for lang in DEFAULT_OCR_LANGUAGES):
        return str(LOCAL_TESSDATA)
    return None
