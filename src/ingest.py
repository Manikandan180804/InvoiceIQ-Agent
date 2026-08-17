"""
Document Ingestion and Normalization Module
Handles PDF, Image (PNG/JPG), and Plain Text documents per PRD Section 5.1
"""

import os
from typing import List, Dict, Any, Optional
from PIL import Image
import io

try:
    import pypdf
    PYPDF_AVAILABLE = True
except ImportError:
    PYPDF_AVAILABLE = False


class IngestedPage:
    def __init__(self, page_num: int, text: str, image: Optional[Image.Image] = None):
        self.page_num = page_num
        self.text = text
        self.image = image

    def to_dict(self) -> Dict[str, Any]:
        return {
            "page_num": self.page_num,
            "text": self.text,
            "has_image": self.image is not None
        }


class IngestedDocument:
    def __init__(self, file_path: str, pages: List[IngestedPage], mime_type: str):
        self.file_path = file_path
        self.file_name = os.path.basename(file_path)
        self.pages = pages
        self.mime_type = mime_type

    @property
    def full_text(self) -> str:
        return "\n--- Page Break ---\n".join(page.text for page in self.pages if page.text.strip())

    @property
    def page_count(self) -> int:
        return len(self.pages)


def ingest_document(file_path: str) -> IngestedDocument:
    """
    Ingests a document file (PDF, Image, Text) and returns a normalized IngestedDocument.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Source file not found: {file_path}")

    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".pdf":
        return _ingest_pdf(file_path)
    elif ext in [".png", ".jpg", ".jpeg", ".bmp", ".tiff"]:
        return _ingest_image(file_path)
    elif ext in [".txt", ".md", ".csv", ".json", ".tsv"]:
        return _ingest_text(file_path)
    else:
        # Fallback to plain text attempt
        return _ingest_text(file_path)


def _ingest_pdf(file_path: str) -> IngestedDocument:
    pages = []
    if PYPDF_AVAILABLE:
        try:
            reader = pypdf.PdfReader(file_path)
            for idx, page in enumerate(reader.pages, 1):
                text = page.extract_text() or ""
                pages.append(IngestedPage(page_num=idx, text=text, image=None))
        except Exception as e:
            pages.append(IngestedPage(page_num=1, text=f"[PDF Extraction Error: {str(e)}]", image=None))
    else:
        pages.append(IngestedPage(page_num=1, text="[pypdf library not available]", image=None))

    return IngestedDocument(file_path=file_path, pages=pages, mime_type="application/pdf")


def _ingest_image(file_path: str) -> IngestedDocument:
    try:
        img = Image.open(file_path)
        # Attempt basic OCR or text note if tesseract/vision is available
        pages = [IngestedPage(page_num=1, text=f"[Image File: {os.path.basename(file_path)}]", image=img)]
    except Exception as e:
        pages = [IngestedPage(page_num=1, text=f"[Image Load Error: {str(e)}]", image=None)]

    return IngestedDocument(file_path=file_path, pages=pages, mime_type="image/" + os.path.splitext(file_path)[1][1:])


def _ingest_text(file_path: str) -> IngestedDocument:
    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()

    pages = [IngestedPage(page_num=1, text=content, image=None)]
    return IngestedDocument(file_path=file_path, pages=pages, mime_type="text/plain")
