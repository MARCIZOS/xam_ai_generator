"""All Groq API interactions live in this module."""

from __future__ import annotations

import json
import os
import re
from typing import Any

from dotenv import load_dotenv
from groq import Groq

load_dotenv()

TEXT_MODEL = "llama-3.3-70b-versatile"
VISION_MODEL = "meta-llama/llama-4-scout-17b-16e-instruct"
TEMPERATURE = 0.3
MAX_TOKENS = 4000


def _strip_json_markdown_fences(content: str) -> str:
    cleaned = content.strip()
    cleaned = re.sub(r"^```(?:json|JSON)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _safe_json_loads(content: str, fallback: Any) -> Any:
    cleaned = _strip_json_markdown_fences(content)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        try:
            match = re.search(r"\{.*\}|\[.*\]", cleaned, flags=re.DOTALL)
            return json.loads(match.group(0)) if match else fallback
        except (json.JSONDecodeError, AttributeError):
            return fallback


def _ensure_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _normalize_exam_payload(payload: dict[str, Any]) -> dict[str, Any]:
    mcqs_raw = _ensure_list(payload.get("mcqs"))
    short_raw = _ensure_list(payload.get("shortAnswers"))
    coding_raw = _ensure_list(payload.get("codingQuestions"))

    mcqs: list[dict[str, Any]] = []
    for idx, item in enumerate(mcqs_raw, start=1):
        if not isinstance(item, dict):
            continue
        question = str(item.get("question", "")).strip()
        options = [str(opt).strip() for opt in _ensure_list(item.get("options")) if str(opt).strip()]
        answer = str(item.get("answer", "")).strip()
        if not question:
            continue
        if len(options) < 4:
            options = (options + ["Option A", "Option B", "Option C", "Option D"])[:4]
        if not answer:
            answer = options[0]
        mcqs.append(
            {
                "id": item.get("id") or f"mcq_{idx}",
                "question": question,
                "options": options[:4],
                "answer": answer,
            }
        )

    short_answers: list[dict[str, Any]] = []
    for idx, item in enumerate(short_raw, start=1):
        if not isinstance(item, dict):
            continue
        question = str(item.get("question", "")).strip()
        key_points = [str(k).strip() for k in _ensure_list(item.get("keyPoints")) if str(k).strip()]
        if not question:
            continue
        short_answers.append(
            {
                "id": item.get("id") or f"short_{idx}",
                "question": question,
                "keyPoints": key_points,
            }
        )

    coding_questions: list[dict[str, Any]] = []
    for idx, item in enumerate(coding_raw, start=1):
        if not isinstance(item, dict):
            continue
        question = str(item.get("question", "")).strip()
        key_points = [str(k).strip() for k in _ensure_list(item.get("keyPoints")) if str(k).strip()]
        if not question:
            continue
        coding_questions.append(
            {
                "id": item.get("id") or f"code_{idx}",
                "question": question,
                "keyPoints": key_points,
            }
        )

    return {
        "title": str(payload.get("title", "Generated Exam")).strip() or "Generated Exam",
        "subject": str(payload.get("subject", "General")).strip() or "General",
        "mcqs": mcqs[:5],
        "shortAnswers": short_answers[:3],
        "codingQuestions": coding_questions[:2],
    }


def _is_complete_exam(exam: dict[str, Any]) -> bool:
    return len(exam.get("mcqs", [])) == 5 and len(exam.get("shortAnswers", [])) == 3


def _call_ai(prompt: str, model: str = TEXT_MODEL) -> str:
    """Single reusable Groq call helper."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("Missing GROQ_API_KEY in environment.")

    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=model,
        temperature=TEMPERATURE,
        max_tokens=MAX_TOKENS,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a strict JSON-only engine. "
                    "Return valid JSON with no markdown fences."
                ),
            },
            {"role": "user", "content": prompt},
        ],
    )
    return response.choices[0].message.content or ""


def generate_exam(chapter_text: str) -> dict[str, Any]:
    snippet = chapter_text[:4000]
    prompt = f"""
Generate an exam from the chapter text below.

Rules:
- Detect subject automatically.
- Return exactly this JSON object shape:
{{
  "title": "string",
  "subject": "string",
  "mcqs": [
    {{
      "id": "mcq_1",
      "question": "string",
      "options": ["A", "B", "C", "D"],
      "answer": "exact option text"
    }}
  ],
  "shortAnswers": [
    {{
      "id": "short_1",
      "question": "string",
      "keyPoints": ["point1", "point2"]
    }}
  ],
  "codingQuestions": [
    {{
      "id": "code_1",
      "question": "string",
      "keyPoints": ["point1", "point2"]
    }}
  ]
}}

Constraints:
- Exactly 5 MCQs and exactly 3 shortAnswers.
- Generate exactly 2 codingQuestions only for programming/CS subjects.
- For non-programming subjects, codingQuestions must be an empty array.
- Keep questions grounded in provided chapter text.

Chapter text:
{snippet}
"""
    repair_prompt = """
Your previous output was invalid or incomplete.
Return ONLY valid JSON matching the required schema.
You must include exactly 5 mcqs and exactly 3 shortAnswers.
"""

    for attempt in range(3):
        raw = _call_ai(prompt if attempt == 0 else f"{prompt}\n{repair_prompt}", model=TEXT_MODEL)
        parsed = _safe_json_loads(raw, fallback={})
        if not isinstance(parsed, dict):
            continue
        normalized = _normalize_exam_payload(parsed)
        if _is_complete_exam(normalized):
            return normalized

    return {
        "title": "Generated Exam",
        "subject": "General",
        "mcqs": [],
        "shortAnswers": [],
        "codingQuestions": [],
    }


def extract_text_from_answer_image(image_bytes: bytes, mime_type: str = "image/png") -> str:
    """Use Groq vision model to OCR answer sheet image."""
    import base64

    b64 = base64.b64encode(image_bytes).decode("utf-8")
    prompt = (
        "Extract all visible text from this student answer image. "
        "Preserve line breaks and question numbering. Return plain text only."
    )

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("Missing GROQ_API_KEY in environment.")

    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=VISION_MODEL,
        temperature=TEMPERATURE,
        max_tokens=MAX_TOKENS,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{mime_type};base64,{b64}"},
                    },
                ],
            }
        ],
    )
    return (response.choices[0].message.content or "").strip()


def evaluate_answers(exam: dict[str, Any], extracted_text: str) -> dict[str, Any]:
    prompt = f"""
Evaluate student answers using this exam JSON and OCR text.
Map OCR answers to nearest matching question IDs.

Exam JSON:
{json.dumps(exam, ensure_ascii=True)}

OCR Text:
{extracted_text}

Return strictly valid JSON with this exact schema:
{{
  "mcqResults": [
    {{
      "id": "mcq_1",
      "studentAnswer": "string",
      "correctAnswer": "string",
      "isCorrect": true,
      "score": 2,
      "maxScore": 2,
      "feedback": "string"
    }}
  ],
  "shortAnswerResults": [
    {{
      "id": "short_1",
      "studentAnswer": "string",
      "score": 0,
      "maxScore": 10,
      "keywordCoverage": ["covered"],
      "missedKeywords": ["missed"],
      "grammarIssues": ["issue"],
      "feedback": "string"
    }}
  ],
  "codingResults": [
    {{
      "id": "code_1",
      "studentAnswer": "string",
      "score": 0,
      "maxScore": 10,
      "keywordCoverage": ["covered"],
      "missedKeywords": ["missed"],
      "grammarIssues": ["issue"],
      "feedback": "string"
    }}
  ],
  "overallFeedback": "string",
  "grammarSummary": "string"
}}

Rules:
- MCQ scoring is binary: 2 or 0 only.
- Short and coding score between 0 and 10.
- Be strict but fair and provide concise feedback.
- codingResults should be empty when no coding questions exist.
"""
    raw = _call_ai(prompt, model=TEXT_MODEL)
    parsed = _safe_json_loads(raw, fallback={})

    return {
        "mcqResults": parsed.get("mcqResults", []),
        "shortAnswerResults": parsed.get("shortAnswerResults", []),
        "codingResults": parsed.get("codingResults", []),
        "overallFeedback": parsed.get("overallFeedback", ""),
        "grammarSummary": parsed.get("grammarSummary", ""),
    }
