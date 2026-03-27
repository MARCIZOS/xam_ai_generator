from __future__ import annotations

from html import escape
from pathlib import Path

import streamlit as st

from services.ai_service import evaluate_answers, generate_exam
from services.evaluator import compute_scorecard
from services.ocr_service import run_ocr_on_uploaded_image
from utils.pdf_parser import extract_text_from_uploaded_file
from utils.ui_helpers import (
    count_chip_html,
    exam_title_html,
    feedback_box_html,
    file_card_html,
    hero_banner_html,
    panel_html,
    question_result_card,
    question_card_html,
    score_ring_html,
    section_header_html,
    stat_bar_html,
    step_progress_html,
    terminal_box_html,
    upload_zone_html,
)

st.set_page_config(page_title="AI Exam Generator & Evaluator", page_icon="🧠", layout="wide")


def _inject_css() -> None:
    css_path = Path("styles/main.css")
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def _init_state() -> None:
    defaults = {
        "step": 1,
        "chapter_text": "",
        "exam": None,
        "extracted_text": "",
        "results": None,
        "scorecard": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _reset_app() -> None:
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.rerun()


def _map_question_text(exam: dict) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for group in ("mcqs", "shortAnswers", "codingQuestions"):
        for item in exam.get(group, []):
            mapping[item.get("id", "")] = item.get("question", "")
    return mapping


def _render_header() -> None:
    st.markdown(
        hero_banner_html(
            "AI Exam Generator & Evaluator",
            "Generate exams from chapters, evaluate answer sheets with AI, and view structured analytics.",
        ),
        unsafe_allow_html=True,
    )
    st.markdown(step_progress_html(st.session_state.step), unsafe_allow_html=True)


def _render_step_1() -> None:
    st.markdown(
        section_header_html("Step 1: Upload Source Chapter", "PDF/TXT input for automatic exam generation."),
        unsafe_allow_html=True,
    )
    st.markdown(
        upload_zone_html("Drop chapter file here", "Mission input supports PDF and TXT documents."),
        unsafe_allow_html=True,
    )
    st.markdown(panel_html("Step 1: Upload Chapter", "Upload a PDF or TXT chapter to generate an exam."), unsafe_allow_html=True)
    uploaded_file = st.file_uploader("Chapter File", type=["pdf", "txt"], key="chapter_file")
    if uploaded_file:
        ext = uploaded_file.name.split(".")[-1] if "." in uploaded_file.name else "file"
        st.markdown(
            file_card_html(uploaded_file.name, uploaded_file.size or 0, ext),
            unsafe_allow_html=True,
        )
    st.markdown(
        '<div class="section-subtitle">💡 Tip: Works best with text-based PDFs</div>',
        unsafe_allow_html=True,
    )

    if uploaded_file and st.button("INITIALIZE EXAM GENERATION", use_container_width=True):
        chapter_text = extract_text_from_uploaded_file(uploaded_file)
        if not chapter_text.strip():
            st.error("Could not extract text from this file.")
            return
        st.session_state.chapter_text = chapter_text
        st.markdown('<div class="section-subtitle fade-in-up">Analyzing<span class="cursor-blink">...</span></div>', unsafe_allow_html=True)
        with st.spinner("Generating exam with AI..."):
            st.session_state.exam = generate_exam(chapter_text)
        if len(st.session_state.exam.get("mcqs", [])) < 5 or len(st.session_state.exam.get("shortAnswers", [])) < 3:
            st.error(
                "Exam generation returned incomplete data. Please try again after verifying your GROQ_API_KEY and internet connection."
            )
            return
        st.session_state.step = 2
        st.rerun()


def _render_questions_only(exam: dict) -> None:
    st.markdown(
        section_header_html("Generated Questions", "Review and then upload answer sheet."),
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<div class="count-row">{count_chip_html("MCQs", len(exam.get("mcqs", [])))}'
        f'{count_chip_html("Short Answers", len(exam.get("shortAnswers", [])))}'
        f'{count_chip_html("Coding", len(exam.get("codingQuestions", [])))}</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        exam_title_html(exam.get("title", "Generated Exam"), exam.get("subject", "General")),
        unsafe_allow_html=True,
    )

    all_items: list[str] = []

    for q in exam.get("mcqs", []):
        all_items.append(
            question_card_html(
                qid=str(q.get("id", "")),
                question=str(q.get("question", "")),
                qtype="MCQ",
                options=[str(opt) for opt in q.get("options", [])],
            )
        )

    for q in exam.get("shortAnswers", []):
        all_items.append(
            question_card_html(
                qid=str(q.get("id", "")),
                question=str(q.get("question", "")),
                qtype="SHORT ANSWER",
                key_points=[str(k) for k in q.get("keyPoints", [])],
            )
        )

    for q in exam.get("codingQuestions", []):
        all_items.append(
            question_card_html(
                qid=str(q.get("id", "")),
                question=str(q.get("question", "")),
                qtype="CODING",
                key_points=[str(k) for k in q.get("keyPoints", [])],
            )
        )

    st.markdown(
        panel_html(
            f"Questions | {escape(str(exam.get('title', 'Generated Exam')))}",
            "".join(all_items) or "<div>No questions generated.</div>",
        ),
        unsafe_allow_html=True,
    )


def _render_step_2() -> None:
    exam = st.session_state.exam
    if not exam:
        st.session_state.step = 1
        st.rerun()
        return

    _render_questions_only(exam)

    st.markdown('<div class="divider-glow"></div>', unsafe_allow_html=True)
    st.markdown(
        section_header_html("📸 UPLOAD YOUR ANSWER SHEET", "Handwritten or typed answers supported."),
        unsafe_allow_html=True,
    )
    st.markdown(panel_html("Upload Answer Sheet", "Upload a handwritten or typed answer image."), unsafe_allow_html=True)
    answer_image = st.file_uploader("Answer Image", type=["png", "jpg", "jpeg"], key="answer_image")

    if answer_image:
        st.image(answer_image, caption="Answer image preview", use_container_width=True)

    col_back, col_eval = st.columns([1, 2], gap="small")
    with col_back:
        if st.button("← Back", use_container_width=True, type="secondary"):
            st.session_state.step = 1
            st.rerun()
    with col_eval:
        run_eval = answer_image and st.button("RUN EVALUATION ENGINE", use_container_width=True)

    if run_eval:
        with st.spinner("Running OCR on answer image..."):
            extracted_text = run_ocr_on_uploaded_image(answer_image)
        st.session_state.extracted_text = extracted_text

        with st.spinner("Evaluating answers with AI..."):
            results = evaluate_answers(exam=exam, extracted_text=extracted_text)

        st.session_state.results = results
        st.session_state.scorecard = compute_scorecard(results)
        st.session_state.step = 3
        st.rerun()


def _render_results_cards(exam: dict, results: dict) -> None:
    q_map = _map_question_text(exam)

    all_cards = []
    for item in results.get("mcqResults", []):
        question = q_map.get(item.get("id", ""), item.get("id", ""))
        all_cards.append(
            question_result_card(
                question_text=question,
                student_answer=item.get("studentAnswer", ""),
                score=float(item.get("score", 0)),
                max_score=float(item.get("maxScore", 2)),
                feedback=item.get("feedback", ""),
                missed_keywords=[],
                grammar_issues=[],
            )
        )

    for item in results.get("shortAnswerResults", []):
        question = q_map.get(item.get("id", ""), item.get("id", ""))
        all_cards.append(
            question_result_card(
                question_text=question,
                student_answer=item.get("studentAnswer", ""),
                score=float(item.get("score", 0)),
                max_score=float(item.get("maxScore", 10)),
                feedback=item.get("feedback", ""),
                missed_keywords=item.get("missedKeywords", []),
                grammar_issues=item.get("grammarIssues", []),
            )
        )

    for item in results.get("codingResults", []):
        question = q_map.get(item.get("id", ""), item.get("id", ""))
        all_cards.append(
            question_result_card(
                question_text=question,
                student_answer=item.get("studentAnswer", ""),
                score=float(item.get("score", 0)),
                max_score=float(item.get("maxScore", 10)),
                feedback=item.get("feedback", ""),
                missed_keywords=item.get("missedKeywords", []),
                grammar_issues=item.get("grammarIssues", []),
            )
        )

    st.markdown(panel_html("● MCQ + Descriptive Results", "".join(all_cards) or "<div>No results available.</div>"), unsafe_allow_html=True)


def _render_step_3() -> None:
    exam = st.session_state.exam
    results = st.session_state.results
    scorecard = st.session_state.scorecard

    if not exam or not results or not scorecard:
        st.session_state.step = 1
        st.rerun()
        return

    st.markdown('<div class="analysis-head">ANALYSIS COMPLETE</div>', unsafe_allow_html=True)
    st.markdown(section_header_html("Evaluation Dashboard", "Performance summary and detailed analysis."), unsafe_allow_html=True)
    left, right = st.columns([1, 2], gap="large")
    with left:
        st.markdown(score_ring_html(scorecard["percentage"], scorecard["grade"]), unsafe_allow_html=True)
        stat_html = "".join(
            [
                stat_bar_html("MCQ", scorecard["mcq_score"], scorecard["mcq_max"]),
                stat_bar_html("Short", scorecard["short_score"], scorecard["short_max"]),
                stat_bar_html(
                    "Coding",
                    scorecard["coding_score"],
                    scorecard["coding_max"] if scorecard["coding_max"] else 1,
                )
                if scorecard["coding_max"]
                else "",
            ]
        )
        st.markdown(panel_html("Score Breakdown", stat_html), unsafe_allow_html=True)
        st.markdown(
            panel_html(
                "Overall Feedback",
                feedback_box_html(results.get("overallFeedback", "No overall feedback.")),
            ),
            unsafe_allow_html=True,
        )
        st.markdown(
            panel_html(
                "Grammar Summary",
                feedback_box_html(results.get("grammarSummary", "No grammar summary.")),
            ),
            unsafe_allow_html=True,
        )
    with right:
        with st.expander("◈ OCR EXTRACTED TEXT", expanded=False):
            st.markdown(
                terminal_box_html(st.session_state.extracted_text or "No OCR text found."),
                unsafe_allow_html=True,
            )

        _render_results_cards(exam=exam, results=results)

    if st.button("↺ START NEW EXAM", use_container_width=True, type="secondary"):
        _reset_app()


def main() -> None:
    _inject_css()
    _init_state()
    _render_header()

    if st.session_state.step == 1:
        _render_step_1()
    elif st.session_state.step == 2:
        _render_step_2()
    else:
        _render_step_3()


if __name__ == "__main__":
    main()
