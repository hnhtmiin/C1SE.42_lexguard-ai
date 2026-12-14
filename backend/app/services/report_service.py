
"""Generate PDF risk reports for completed contract analyses.

The service consumes AnalysisResultOut and does not access the database.
Only citations already verified and returned by the backend are included.
"""

from __future__ import annotations

import logging
import os
from datetime import datetime
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.schemas.analysis import AnalysisResultOut

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------

NAVY = colors.HexColor("#1B2D4E")
GOLD = colors.HexColor("#C6A15B")
RED = colors.HexColor("#D9534F")
ORANGE = colors.HexColor("#E6953B")
GREEN = colors.HexColor("#4B9863")
GRAY = colors.HexColor("#858585")
LIGHT_BG = colors.HexColor("#F4F6F9")
BORDER = colors.HexColor("#DCE1E8")
TEXT = colors.HexColor("#293241")
MUTED = colors.HexColor("#687386")

PAGE_WIDTH, PAGE_HEIGHT = A4

FONT_REGULAR = "LexGuardFont"
FONT_BOLD = "LexGuardFontBold"

DISCLAIMER = (
    "DISCLAIMER: LexGuard AI is a reference tool only "
    "and does not replace professional legal advice from a lawyer."
)

RISK_COLORS = {
    "HIGH": RED,
    "MEDIUM": ORANGE,
    "LOW": GREEN,
    "INSUFFICIENT_EVIDENCE": GRAY,
}


class PDFFontNotFoundError(RuntimeError):
    """Raised when no Vietnamese-compatible TrueType font is available."""


# ---------------------------------------------------------------------
# Font registration
# ---------------------------------------------------------------------

def _register_fonts() -> None:
    """Register a Unicode font with Vietnamese character support.

    Font paths can be configured through:
        LEXGUARD_PDF_FONT
        LEXGUARD_PDF_FONT_BOLD

    Windows Times New Roman/Arial and common Linux DejaVu/Noto
    installations are supported.
    """

    configured_regular = os.getenv("LEXGUARD_PDF_FONT")
    configured_bold = os.getenv("LEXGUARD_PDF_FONT_BOLD")

    base_dir = Path(__file__).resolve().parents[2]

    regular_candidates = [
        Path(configured_regular) if configured_regular else None,
        Path("C:/Windows/Fonts/times.ttf"),
        base_dir / "assets" / "fonts" / "DejaVuSans.ttf",
        Path("C:/Windows/Fonts/arial.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"),
    ]

    bold_candidates = [
        Path(configured_bold) if configured_bold else None,
        Path("C:/Windows/Fonts/timesbd.ttf"),
        base_dir / "assets" / "fonts" / "DejaVuSans-Bold.ttf",
        Path("C:/Windows/Fonts/arialbd.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"),
    ]

    regular_path = next(
        (path for path in regular_candidates if path and path.is_file()),
        None,
    )

    if regular_path is None:
        raise PDFFontNotFoundError(
            "Không tìm thấy font Unicode hỗ trợ tiếng Việt. "
            "Hãy cài Times New Roman, DejaVu Sans hoặc "
            "cấu hình LEXGUARD_PDF_FONT."
        )

    bold_path = next(
        (path for path in bold_candidates if path and path.is_file()),
        regular_path,
    )

    # Avoid duplicate registration when multiple reports are generated.
    registered = set(pdfmetrics.getRegisteredFontNames())

    if FONT_REGULAR not in registered:
        pdfmetrics.registerFont(
            TTFont(FONT_REGULAR, str(regular_path))
        )

    if FONT_BOLD not in registered:
        pdfmetrics.registerFont(
            TTFont(FONT_BOLD, str(bold_path))
        )

    logger.debug(
        "PDF fonts registered: regular=%s, bold=%s",
        regular_path,
        bold_path,
    )


# ---------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------

def _value(value) -> str:
    """Convert Enum or ordinary values to strings."""

    if value is None:
        return ""

    return str(getattr(value, "value", value))


def _safe_text(value, default: str = "N/A") -> str:
    """Escape user/database text before inserting it into ReportLab XML."""

    if value is None:
        return default

    text = str(value).strip()

    if not text:
        return default

    return escape(text).replace("\r\n", "\n").replace(
        "\n", "<br/>"
    ).replace("\r", "<br/>")


def _paragraph(
    value,
    style: ParagraphStyle,
    default: str = "N/A",
) -> Paragraph:
    return Paragraph(_safe_text(value, default), style)


def _create_styles():
    styles = getSampleStyleSheet()

    return {
        "title": ParagraphStyle(
            "LexGuardTitle",
            parent=styles["Title"],
            fontName=FONT_BOLD,
            fontSize=19,
            leading=25,
            textColor=NAVY,
            alignment=TA_CENTER,
            spaceAfter=5,
        ),
        "subtitle": ParagraphStyle(
            "LexGuardSubtitle",
            fontName=FONT_REGULAR,
            fontSize=9,
            leading=13,
            textColor=MUTED,
            alignment=TA_CENTER,
            spaceAfter=8,
        ),
        "section": ParagraphStyle(
            "LexGuardSection",
            fontName=FONT_BOLD,
            fontSize=12,
            leading=17,
            textColor=NAVY,
            spaceBefore=12,
            spaceAfter=7,
            keepWithNext=True,
        ),
        "body": ParagraphStyle(
            "LexGuardBody",
            fontName=FONT_REGULAR,
            fontSize=9,
            leading=14,
            textColor=TEXT,
            alignment=TA_LEFT,
            wordWrap="LTR",
        ),
        "small": ParagraphStyle(
            "LexGuardSmall",
            fontName=FONT_REGULAR,
            fontSize=8,
            leading=11,
            textColor=MUTED,
        ),
        "label": ParagraphStyle(
            "LexGuardLabel",
            fontName=FONT_BOLD,
            fontSize=8,
            leading=11,
            textColor=NAVY,
        ),
        "clause_title": ParagraphStyle(
            "LexGuardClauseTitle",
            fontName=FONT_BOLD,
            fontSize=10,
            leading=14,
            textColor=NAVY,
            spaceAfter=4,
        ),
        "citation": ParagraphStyle(
            "LexGuardCitation",
            fontName=FONT_REGULAR,
            fontSize=8,
            leading=12,
            textColor=TEXT,
            leftIndent=8,
        ),
        "risk": ParagraphStyle(
            "LexGuardRisk",
            fontName=FONT_BOLD,
            fontSize=8,
            leading=11,
            alignment=TA_CENTER,
        ),
        "footer": ParagraphStyle(
            "LexGuardFooter",
            fontName=FONT_REGULAR,
            fontSize=7,
            leading=9,
            textColor=MUTED,
            alignment=TA_CENTER,
        ),
    }


def _format_datetime(value) -> str:
    if value is None:
        return "N/A"

    if isinstance(value, str):
        return value

    if isinstance(value, datetime):
        return value.strftime("%d/%m/%Y %H:%M")

    return str(value)


def _format_confidence(value) -> str:
    if value is None:
        return "N/A"

    try:
        confidence = float(value)

        if not 0 <= confidence <= 1:
            return "N/A"

        return f"{confidence * 100:.1f}%"
    except (TypeError, ValueError):
        return "N/A"


# ---------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------

def _build_summary(result: AnalysisResultOut) -> dict:
    """Use API summary when available; otherwise calculate from clauses."""

    if result.summary is not None:
        return {
            "total": result.summary.total_clauses,
            "high": result.summary.high,
            "medium": result.summary.medium,
            "low": result.summary.low,
            "insufficient": result.summary.insufficient,
        }

    summary = {
        "total": len(result.clauses),
        "high": 0,
        "medium": 0,
        "low": 0,
        "insufficient": 0,
    }

    for clause in result.clauses:
        assessment = _value(clause.assessment_status)
        risk = _value(clause.risk_level)

        if assessment == "INSUFFICIENT_EVIDENCE":
            summary["insufficient"] += 1
        elif risk == "HIGH":
            summary["high"] += 1
        elif risk == "MEDIUM":
            summary["medium"] += 1
        elif risk == "LOW":
            summary["low"] += 1

    return summary


def _build_summary_table(summary: dict, width: float) -> Table:
    items = [
        ("HIGH", summary["high"], RED),
        ("MEDIUM", summary["medium"], ORANGE),
        ("LOW", summary["low"], GREEN),
        ("INSUFFICIENT", summary["insufficient"], GRAY),
    ]

    cell_width = width / 4
    cells = []

    for label, count, color in items:
        cell = Table(
            [
                [
                    Paragraph(
                        f'<font color="{color.hexval()}"><b>{count}</b></font>',
                        ParagraphStyle(
                            f"Count{label}",
                            fontName=FONT_BOLD,
                            fontSize=19,
                            alignment=TA_CENTER,
                            leading=23,
                        ),
                    )
                ],
                [
                    Paragraph(
                        escape(label),
                        ParagraphStyle(
                            f"Label{label}",
                            fontName=FONT_BOLD,
                            fontSize=7,
                            textColor=MUTED,
                            alignment=TA_CENTER,
                            leading=10,
                        ),
                    )
                ],
            ],
            colWidths=[cell_width],
        )
        cells.append(cell)

    table = Table([cells], colWidths=[cell_width] * 4)

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
        ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
    ]))

    return table


# ---------------------------------------------------------------------
# Clause details
# ---------------------------------------------------------------------

def _build_clause_block(clause, index: int, width: float, styles) -> list:
    elements = []

    assessment = _value(clause.assessment_status)
    risk = _value(clause.risk_level)

    if assessment == "INSUFFICIENT_EVIDENCE":
        risk_key = "INSUFFICIENT_EVIDENCE"
        risk_label = "INSUFFICIENT EVIDENCE"
    else:
        risk_key = risk if risk in RISK_COLORS else "INSUFFICIENT_EVIDENCE"
        risk_label = risk or "UNCLASSIFIED"

    risk_color = RISK_COLORS[risk_key]

    clause_number = (
        f"Article {clause.clause_no}"
        if clause.clause_no is not None
        else f"Clause {index}"
    )

    heading = Paragraph(
        escape(clause_number),
        styles["clause_title"],
    )

    badge = Table(
        [[Paragraph(
            f'<font color="#FFFFFF"><b>{escape(risk_label)}</b></font>',
            styles["risk"],
        )]],
        colWidths=[width * 0.30],
    )

    badge.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), risk_color),
        ("BOX", (0, 0), (-1, -1), 0.5, risk_color),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))

    elements.append(
        KeepTogether([
            heading,
            badge,
            Spacer(1, 5),
        ])
    )

    elements.append(Paragraph("<b>Clause content</b>", styles["label"]))
    elements.append(_paragraph(clause.content, styles["body"]))
    elements.append(Spacer(1, 5))

    elements.append(Paragraph("<b>Assessment explanation</b>", styles["label"]))
    elements.append(_paragraph(clause.reason, styles["body"]))
    elements.append(Spacer(1, 5))

    if assessment == "INSUFFICIENT_EVIDENCE":
        elements.append(
            Paragraph(
                '<font color="#858585"><b>'
                "The available verified legal evidence is insufficient "
                "to establish a risk conclusion."
                "</b></font>",
                styles["small"],
            )
        )
    else:
        violation = (
            "Yes" if clause.is_violation is True
            else "No" if clause.is_violation is False
            else "N/A"
        )

        elements.append(
            Paragraph(
                f"<b>Violation:</b> {escape(violation)}"
                f"&nbsp;&nbsp;&nbsp; <b>Confidence:</b> "
                f"{_format_confidence(clause.confidence)}",
                styles["body"],
            )
        )

    elements.append(Spacer(1, 7))

    citations = clause.citations or []

    elements.append(Paragraph("<b>Verified legal citations</b>", styles["label"]))
    elements.append(Spacer(1, 3))

    if not citations:
        elements.append(
            Paragraph("No verified legal citation available.", styles["small"])
        )
    else:
        for citation_index, citation in enumerate(citations, start=1):
            citation_text = (
                f"<b>{citation_index}. {_safe_text(citation.law)}</b>"
                f" - {_safe_text(citation.article)}"
            )

            elements.append(
                Paragraph(citation_text, styles["citation"])
            )

            if citation.quote:
                elements.append(
                    Paragraph(
                        f'“{_safe_text(citation.quote)}”',
                        styles["citation"],
                    )
                )

            elements.append(Spacer(1, 3))

    elements.append(Spacer(1, 7))
    elements.append(
        HRFlowable(
            width="100%",
            thickness=0.5,
            color=BORDER,
            spaceBefore=2,
            spaceAfter=7,
        )
    )

    return elements


# ---------------------------------------------------------------------
# Page footer
# ---------------------------------------------------------------------

def _draw_page_footer(canvas, document) -> None:
    canvas.saveState()

    page_number = canvas.getPageNumber()

    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(
        20 * mm,
        19 * mm,
        PAGE_WIDTH - 20 * mm,
        19 * mm,
    )

    canvas.setFont(FONT_REGULAR, 7)
    canvas.setFillColor(MUTED)

    canvas.drawCentredString(
        PAGE_WIDTH / 2,
        13 * mm,
        DISCLAIMER,
    )

    canvas.drawRightString(
        PAGE_WIDTH - 20 * mm,
        7 * mm,
        f"Page {page_number}",
    )

    canvas.restoreState()


# ---------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------

def generate_analysis_report_pdf(
    result: AnalysisResultOut,
    *,
    generated_at: datetime | None = None,
) -> bytes:
    """Generate a PDF risk report from an analysis result.

    Args:
        result: Existing AnalysisResultOut returned by AnalysisService.
        generated_at: Optional report generation timestamp.

    Returns:
        PDF document bytes.

    Raises:
        ValueError: If the analysis has not completed.
        PDFFontNotFoundError: If a Vietnamese-compatible font is missing.
    """

    if _value(result.status) != "completed":
        raise ValueError(
            "Only completed analysis sessions can generate PDF reports."
        )

    if not result.clauses:
        raise ValueError(
            "Cannot generate a report without analysis clauses."
        )

    _register_fonts()
    styles = _create_styles()

    generated_at = generated_at or datetime.now()
    summary = _build_summary(result)

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=18 * mm,
        bottomMargin=28 * mm,
        title="LexGuard AI - Contract Risk Analysis Report",
        author="LexGuard AI",
        subject="Contract Risk Analysis",
    )

    content_width = PAGE_WIDTH - 40 * mm
    story = []

    # Header
    story.append(
        Paragraph("LEXGUARD AI", styles["title"])
    )
    story.append(
        Paragraph(
            "CONTRACT RISK ANALYSIS REPORT",
            styles["subtitle"],
        )
    )

    story.append(
        HRFlowable(
            width="100%",
            thickness=1.5,
            color=GOLD,
            spaceBefore=3,
            spaceAfter=10,
        )
    )

    # Session information
    story.append(
        Paragraph("1. ANALYSIS INFORMATION", styles["section"])
    )

    contract_type = _value(result.contract_type).upper() or "N/A"

    information = [
        [
            Paragraph("Session ID", styles["label"]),
            Paragraph(_safe_text(result.session_id), styles["body"]),
        ],
        [
            Paragraph("Contract type", styles["label"]),
            Paragraph(escape(contract_type), styles["body"]),
        ],
        [
            Paragraph("Report generated", styles["label"]),
            Paragraph(
                escape(_format_datetime(generated_at)),
                styles["body"],
            ),
        ],
        [
            Paragraph("Analysis status", styles["label"]),
            Paragraph("COMPLETED", styles["body"]),
        ],
    ]

    info_table = Table(
        information,
        colWidths=[content_width * 0.28, content_width * 0.72],
    )

    info_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), LIGHT_BG),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))

    story.append(info_table)

    # Summary
    story.append(
        Paragraph("2. RISK SUMMARY", styles["section"])
    )

    story.append(
        Paragraph(
            f"Total analyzed clauses: <b>{summary['total']}</b>",
            styles["body"],
        )
    )
    story.append(Spacer(1, 7))
    story.append(_build_summary_table(summary, content_width))

    # Clause details
    story.append(
        Paragraph("3. CLAUSE-BY-CLAUSE ANALYSIS", styles["section"])
    )

    for index, clause in enumerate(result.clauses, start=1):
        story.extend(
            _build_clause_block(
                clause,
                index,
                content_width,
                styles,
            )
        )

    # Final disclaimer inside the document body as well.
    story.append(
        Paragraph("4. IMPORTANT NOTICE", styles["section"])
    )

    story.append(
        Paragraph(
            escape(DISCLAIMER),
            styles["body"],
        )
    )

    document.build(
        story,
        onFirstPage=_draw_page_footer,
        onLaterPages=_draw_page_footer,
    )

    pdf_bytes = buffer.getvalue()
    buffer.close()

    logger.info(
        "Generated PDF report for session %s (%d bytes)",
        result.session_id,
        len(pdf_bytes),
    )

    return pdf_bytes


# Backward-friendly short alias for callers that prefer a generic name.
generate_report_pdf = generate_analysis_report_pdf
