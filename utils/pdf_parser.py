"""Utilities for extracting text from uploaded chapter files."""

from __future__ import annotations

from io import BytesIO

import fitz  # PyMuPDF


def extract_text_from_uploaded_file(uploaded_file) -> str:
    """Extract text from PDF or TXT uploads."""
    if not uploaded_file:
        return ""

    suffix = uploaded_file.name.lower().split(".")[-1]
    file_bytes = uploaded_file.getvalue()

    if suffix == "pdf":
        return extract_text_from_pdf_bytes(file_bytes)
    if suffix == "txt":
        return file_bytes.decode("utf-8", errors="ignore")

    return ""


def extract_text_from_pdf_bytes(file_bytes: bytes) -> str:
    """Extract all text from a PDF using PyMuPDF only."""
    text_parts: list[str] = []
    with fitz.open(stream=BytesIO(file_bytes), filetype="pdf") as doc:
        for page in doc:
            text_parts.append(page.get_text("text"))
    return "\n".join(text_parts).strip()
