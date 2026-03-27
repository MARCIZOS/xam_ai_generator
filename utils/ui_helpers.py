"""Reusable HTML snippets for Streamlit markdown rendering."""

from __future__ import annotations

from html import escape


def step_progress_html(current_step: int) -> str:
    labels = ["Upload Chapter", "View Exam", "Results Dashboard"]
    nodes = []
    for idx, label in enumerate(labels, start=1):
        state = "active" if idx == current_step else "done" if idx < current_step else "pending"
        symbol = "✓" if state == "done" else str(idx)
        nodes.append(
            (
                f'<div class="step-item {state}">'
                f'<div class="step-index">{symbol}</div>'
                f'<div class="step-label">{escape(label)}</div>'
                "</div>"
            )
        )
    progress = max(0, min(100, int(((current_step - 1) / 2) * 100)))
    return (
        '<div class="stepper-shell">'
        f'<div class="stepper-line"><span style="width:{progress}%"></span></div>'
        f'<div class="step-wrap">{"".join(nodes)}</div>'
        "</div>"
    )


def panel_html(title: str, body_html: str) -> str:
    return (
        '<div class="panel-card">'
        f'<div class="panel-title">{escape(title)}</div>'
        f'<div class="panel-body">{body_html}</div>'
        "</div>"
    )


def hero_banner_html(title: str, subtitle: str) -> str:
    return (
        '<div class="hero-banner">'
        f'<div class="hero-title">{escape(title)}</div>'
        f'<div class="hero-subtitle">{escape(subtitle)}</div>'
        "</div>"
    )


def section_header_html(title: str, subtitle: str = "") -> str:
    subtitle_html = f'<div class="section-subtitle">{escape(subtitle)}</div>' if subtitle else ""
    return (
        '<div class="section-header">'
        f'<div class="section-title">{escape(title)}</div>'
        f"{subtitle_html}"
        "</div>"
    )


def count_chip_html(label: str, value: int) -> str:
    return (
        '<div class="count-chip">'
        f'<span class="count-chip-label">{escape(label)}</span>'
        f'<span class="count-chip-value">{value}</span>'
        "</div>"
    )


def upload_zone_html(title: str, subtitle: str) -> str:
    return (
        '<div class="upload-zone">'
        '<div class="upload-icon">⬆</div>'
        f'<div class="upload-zone-title">{escape(title)}</div>'
        f'<div class="upload-zone-sub">{escape(subtitle)}</div>'
        "</div>"
    )


def file_card_html(name: str, size_bytes: int, ext: str) -> str:
    size_mb = size_bytes / (1024 * 1024) if size_bytes else 0
    return (
        '<div class="file-card">'
        '<div class="file-icon">📄</div>'
        '<div class="file-meta">'
        f'<div class="file-name">{escape(name)}</div>'
        f'<div class="file-size">{size_mb:.2f} MB</div>'
        "</div>"
        f'<div class="file-badge">{escape(ext.upper())}</div>'
        "</div>"
    )


def exam_title_html(title: str, subject: str) -> str:
    return (
        '<div class="exam-header">'
        f'<div class="exam-title">{escape(title)}</div>'
        f'<div class="subject-pill">{escape(subject)}</div>'
        "</div>"
    )


def question_card_html(
    qid: str,
    question: str,
    qtype: str,
    options: list[str] | None = None,
    key_points: list[str] | None = None,
) -> str:
    q_type = escape(qtype.upper())
    card_class = "q-card mission-card code-card" if "CODING" in q_type else "q-card mission-card"
    head = (
        f'<div class="{card_class}">'
        f'<div class="q-type-label">{q_type}</div>'
        f'<div class="q-title">{escape(qid)}: {escape(question)}</div>'
    )
    if options:
        labels = ["A", "B", "C", "D"]
        chips = []
        for idx, opt in enumerate(options[:4]):
            marker = labels[idx] if idx < len(labels) else str(idx + 1)
            chips.append(
                '<div class="opt-chip">'
                f'<span class="opt-key">{marker}</span>'
                f'<span class="opt-text">{escape(str(opt))}</span>'
                "</div>"
            )
        return f"{head}<div class='opt-grid'>{''.join(chips)}</div></div>"

    if key_points:
        kp = "".join([f'<span class="chip chip-info">{escape(str(k))}</span>' for k in key_points])
        return (
            f"{head}<div class='keyword-label'>Keywords to cover:</div>"
            f"<div class='q-chips'>{kp}</div></div>"
        )

    return f"{head}</div>"


def score_ring_html(percentage: float, grade: str) -> str:
    pct = max(0.0, min(100.0, percentage))
    ring_class = "ring-good" if pct >= 80 else "ring-mid" if pct >= 60 else "ring-bad"
    return f"""
    <div class="score-ring-wrap fade-in-up">
      <div class="score-ring {ring_class}" style="--pct:{pct};">
        <div class="score-ring-inner">
          <div class="score-percent">{pct:.1f}%</div>
          <div class="score-grade">Grade {escape(grade)}</div>
        </div>
      </div>
    </div>
    """


def stat_bar_html(label: str, value: float, max_value: float) -> str:
    ratio = 0.0 if max_value <= 0 else max(0.0, min(100.0, (value / max_value) * 100.0))
    level = "bar-good" if ratio >= 80 else "bar-mid" if ratio >= 60 else "bar-bad"
    return f"""
    <div class="stat-row fade-in-up">
        <div class="stat-label">{escape(label)}</div>
        <div class="stat-track">
            <div class="stat-fill {level}" style="--w:{ratio}%"></div>
        </div>
        <div class="stat-value">{value:.1f}/{max_value:.1f}</div>
    </div>
    """


def badge_chip(text: str, kind: str = "neutral") -> str:
    return f'<span class="chip chip-{escape(kind)}">{escape(text)}</span>'


def question_result_card(
    question_text: str,
    student_answer: str,
    score: float,
    max_score: float,
    feedback: str,
    missed_keywords: list[str] | None = None,
    grammar_issues: list[str] | None = None,
) -> str:
    ratio = 0.0 if max_score <= 0 else score / max_score
    border = "good" if ratio >= 0.95 else "partial" if ratio >= 0.5 else "bad"
    verdict = "CORRECT" if ratio >= 0.95 else "PARTIAL" if ratio >= 0.5 else "WRONG"

    chips = []
    for item in (missed_keywords or []):
        chips.append(badge_chip(f"Missed: {item}", "missed"))
    for item in (grammar_issues or []):
        chips.append(badge_chip(f"Grammar: {item}", "grammar"))
    chips_html = "".join(chips) if chips else badge_chip("No major issues", "ok")

    answer_line = ""
    if ratio < 0.95 and max_score <= 2:
        answer_line = badge_chip(f"Your answer: {student_answer or 'N/A'}", "missed")
    return (
        f'<div class="q-card {border} fade-in-up">'
        '<div class="result-top-row">'
        f'<div class="result-qid">{escape(question_text[:40])}</div>'
        f'<div class="verdict-badge {border}">{verdict}</div>'
        "</div>"
        f'<div class="q-title">{escape(question_text)}</div>'
        f'<div class="q-meta">{score:.1f}/{max_score:.1f} PTS</div>'
        f'<div class="q-answer"><strong>Student:</strong> {escape(student_answer or "No answer detected")}</div>'
        f'<div class="q-feedback">{escape(feedback or "No feedback.")}</div>'
        f'<div class="q-chips">{answer_line}{chips_html}</div>'
        "</div>"
    )


def terminal_box_html(text: str) -> str:
    return f'<div class="terminal-box"><div class="scanline"></div><pre>{escape(text)}</pre></div>'


def feedback_box_html(text: str) -> str:
    return (
        '<div class="feedback-box">'
        '<div class="feedback-head">SYSTEM FEEDBACK <span class="cursor-blink">█</span></div>'
        f'<div class="feedback-copy"><em>{escape(text)}</em></div>'
        "</div>"
    )
