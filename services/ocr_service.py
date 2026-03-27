"""OCR service wrapper that delegates vision work to ai_service."""

from __future__ import annotations

from services.ai_service import extract_text_from_answer_image


def run_ocr_on_uploaded_image(uploaded_image) -> str:
    if not uploaded_image:
        return ""
    return extract_text_from_answer_image(
        image_bytes=uploaded_image.getvalue(),
        mime_type=uploaded_image.type or "image/png",
    )
