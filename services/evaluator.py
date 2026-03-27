"""Scoring and grade computations."""

from __future__ import annotations

from typing import Any


def compute_scorecard(results: dict[str, Any]) -> dict[str, Any]:
    mcq_score = sum(item.get("score", 0) for item in results.get("mcqResults", []))
    mcq_max = 10

    short_score = sum(item.get("score", 0) for item in results.get("shortAnswerResults", []))
    short_max = 30

    coding_results = results.get("codingResults", [])
    coding_score = sum(item.get("score", 0) for item in coding_results)
    coding_max = 20 if coding_results else 0

    total_score = mcq_score + short_score + coding_score
    total_max = mcq_max + short_max + coding_max
    percentage = (total_score / total_max * 100.0) if total_max else 0.0

    return {
        "mcq_score": mcq_score,
        "mcq_max": mcq_max,
        "short_score": short_score,
        "short_max": short_max,
        "coding_score": coding_score,
        "coding_max": coding_max,
        "total_score": total_score,
        "total_max": total_max,
        "percentage": round(percentage, 2),
        "grade": grade_from_percentage(percentage),
    }


def grade_from_percentage(percentage: float) -> str:
    if percentage >= 90:
        return "A"
    if percentage >= 80:
        return "B"
    if percentage >= 70:
        return "C"
    if percentage >= 60:
        return "D"
    return "F"
