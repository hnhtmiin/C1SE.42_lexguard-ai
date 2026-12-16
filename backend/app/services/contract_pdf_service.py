
"""PDF export service for generated labor and residential lease contracts."""

import re
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.services.report_service import (
    FONT_BOLD,
    FONT_ITALIC,
    FONT_REGULAR,
    _register_fonts,
)


VALID_CONTRACT_TYPES = {"labor", "lease"}

BLACK = colors.HexColor("#000000")
LIGHT_LINE = colors.HexColor("#AAB7C4")


def _normalize_contract_text(text: str, contract_type: str) -> str:
    """Normalize contract labels before rendering the PDF.

    Residential lease contracts use the CCCD/CMND label.
    Phone fields are preserved as part of the supplied contract text.
    """

    if contract_type == "lease":
        text = re.sub(
            r"Số giấy tờ",
            "Số CCCD/CMND",
            text,
            flags=re.IGNORECASE,
        )

    return text


def _extract_title(lines: list[str], contract_type: str) -> str:
    """Find the contract title without changing the supplied content."""

    for line in lines:
        normalized = line.strip().upper()

        if normalized.startswith("HỢP ĐỒNG"):
            return line.strip()

    return (
        "HỢP ĐỒNG LAO ĐỘNG"
        if contract_type == "labor"
        else "HỢP ĐỒNG THUÊ NHÀ Ở"
    )


def _extract_organization_name(
    lines: list[str],
    contract_type: str,
) -> str:
    """Extract the employer name for labor contracts only."""

    if contract_type != "labor":
        return ""

    patterns = (
        r"Tên đơn vị/người sử dụng lao động\s*:\s*(.+)",
        r"Tên người sử dụng lao động\s*:\s*(.+)",
    )

    for line in lines:
        for pattern in patterns:
            match = re.search(pattern, line, re.IGNORECASE)

            if match and match.group(1).strip():
                return match.group(1).strip()

    return "NGƯỜI SỬ DỤNG LAO ĐỘNG"


def _make_styles():
    """Create typography using the bundled Times New Roman font family."""

    sample_styles = getSampleStyleSheet()

    return {
        "body": ParagraphStyle(
            "ContractBody",
            parent=sample_styles["Normal"],
            fontName=FONT_REGULAR,
            fontSize=13,
            leading=18,
            textColor=BLACK,
            alignment=TA_JUSTIFY,
            spaceAfter=5,
            splitLongWords=1,
        ),
        "title": ParagraphStyle(
            "ContractTitle",
            parent=sample_styles["Title"],
            fontName=FONT_BOLD,
            fontSize=17,
            leading=23,
            alignment=TA_CENTER,
            textColor=BLACK,
            spaceBefore=12,
            spaceAfter=12,
        ),
        "section": ParagraphStyle(
            "ContractSection",
            parent=sample_styles["Normal"],
            fontName=FONT_BOLD,
            fontSize=13,
            leading=19,
            textColor=BLACK,
            spaceBefore=12,
            spaceAfter=5,
            keepWithNext=True,
        ),
        "subsection": ParagraphStyle(
            "ContractSubsection",
            parent=sample_styles["Normal"],
            fontName=FONT_BOLD,
            fontSize=13,
            leading=18,
            textColor=BLACK,
            spaceBefore=6,
            spaceAfter=4,
            keepWithNext=True,
        ),
        "legal_basis": ParagraphStyle(
            "ContractLegalBasis",
            parent=sample_styles["Normal"],
            fontName=FONT_ITALIC,
            fontSize=13,
            leading=18,
            textColor=BLACK,
            alignment=TA_JUSTIFY,
            spaceAfter=4,
        ),
        "contract_number": ParagraphStyle(
            "ContractNumber",
            parent=sample_styles["Normal"],
            fontName=FONT_BOLD,
            fontSize=13,
            leading=18,
            alignment=TA_CENTER,
            textColor=BLACK,
            spaceBefore=4,
            spaceAfter=8,
        ),
        "header_left": ParagraphStyle(
            "ContractHeaderLeft",
            parent=sample_styles["Normal"],
            fontName=FONT_BOLD,
            fontSize=11,
            leading=15,
            alignment=TA_CENTER,
            textColor=BLACK,
        ),
        "header_right": ParagraphStyle(
            "ContractHeaderRight",
            parent=sample_styles["Normal"],
            fontName=FONT_BOLD,
            fontSize=11,
            leading=15,
            alignment=TA_CENTER,
            textColor=BLACK,
        ),
        "signature_title": ParagraphStyle(
            "ContractSignatureTitle",
            parent=sample_styles["Normal"],
            fontName=FONT_BOLD,
            fontSize=13,
            leading=18,
            alignment=TA_CENTER,
            textColor=BLACK,
        ),
        "signature_note": ParagraphStyle(
            "ContractSignatureNote",
            parent=sample_styles["Normal"],
            fontName=FONT_REGULAR,
            fontSize=13,
            leading=17,
            alignment=TA_CENTER,
            textColor=BLACK,
        ),
        "signature_line": ParagraphStyle(
            "ContractSignatureLine",
            parent=sample_styles["Normal"],
            fontName=FONT_REGULAR,
            fontSize=13,
            leading=17,
            alignment=TA_CENTER,
            textColor=BLACK,
        ),
    }


def _build_letterhead(
    organization_name: str,
    contract_type: str,
    styles: dict,
):
    """Build the administrative letterhead.

    Labor:
        Employer name on the left, national header on the right.

    Lease:
        Keep the left column empty and retain the national header
        in the right column, regardless of whether the lessor is
        an individual or an organization.
    """

    national_header = Paragraph(
        "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM<br/>"
        "Độc lập - Tự do - Hạnh phúc",
        styles["header_right"],
    )

    if contract_type == "lease":
        left_header = Paragraph(
            "",
            styles["header_left"],
        )
    else:
        left_header = Paragraph(
            escape(organization_name.upper()),
            styles["header_left"],
        )

    table = Table(
        [[left_header, national_header]],
        colWidths=[80 * mm, 80 * mm],
        hAlign="CENTER",
    )

    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("LEFTPADDING", (0, 0), (-1, -1), 3),
                ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )

    return table


def _is_section_heading(line: str) -> bool:
    return bool(
        re.match(
            r"^\s*(ĐIỀU\s+\d+|CHƯƠNG\s+[IVXLCDM\d]+)",
            line,
            re.IGNORECASE,
        )
    )


def _is_subsection_heading(line: str) -> bool:
    return bool(
        re.match(
            r"^\s*(\d+\.\s+|[a-zđ]\)\s+)",
            line,
            re.IGNORECASE,
        )
    )


def _is_signature_heading(
    line: str,
    contract_type: str,
) -> bool:
    """Recognize a signature heading containing both signing parties."""

    normalized = " ".join(line.upper().split())

    if len(normalized) > 180:
        return False

    if contract_type == "labor":
        employer_label = "ĐẠI DIỆN NGƯỜI SỬ DỤNG LAO ĐỘNG"

        if not normalized.startswith(employer_label):
            return False

        remaining_text = normalized[len(employer_label):]

        return bool(
            re.search(r"\bNGƯỜI LAO ĐỘNG\b", remaining_text)
        )

    if contract_type == "lease":
        return (
            bool(re.search(r"\bBÊN CHO THUÊ\b", normalized))
            and bool(re.search(r"\bBÊN THUÊ\b", normalized))
        )

    return False


def _split_signature_columns(line: str) -> list[str]:
    """Split a signature line into left and right columns."""

    parts = re.split(r"\s{2,}", line.strip(), maxsplit=1)

    if len(parts) < 2:
        return [line.strip(), ""]

    return parts


def _build_signature_table(lines: list[str], styles: dict):
    """Format the two signing parties into separate columns."""

    titles = [line.strip() for line in lines if line.strip()]

    if not titles:
        return None

    title_parts = _split_signature_columns(titles[0])

    note_parts = (
        _split_signature_columns(titles[1])
        if len(titles) > 1
        else ["", ""]
    )

    signature_parts = (
        _split_signature_columns(titles[2])
        if len(titles) > 2
        else ["", ""]
    )

    data = [
        [
            Paragraph(
                escape(title_parts[0]),
                styles["signature_title"],
            ),
            Paragraph(
                escape(title_parts[1]),
                styles["signature_title"],
            ),
        ],
        [
            Paragraph(
                escape(note_parts[0]),
                styles["signature_note"],
            ),
            Paragraph(
                escape(note_parts[1]),
                styles["signature_note"],
            ),
        ],
        [
            Paragraph(
                "<br/><br/><br/>",
                styles["signature_line"],
            ),
            Paragraph(
                "<br/><br/><br/>",
                styles["signature_line"],
            ),
        ],
        [
            Paragraph(
                escape(signature_parts[0]),
                styles["signature_line"],
            ),
            Paragraph(
                escape(signature_parts[1]),
                styles["signature_line"],
            ),
        ],
    ]

    table = Table(
        data,
        colWidths=[80 * mm, 80 * mm],
        hAlign="CENTER",
    )

    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )

    return table


def _build_contract_content(
    lines: list[str],
    title: str,
    contract_type: str,
    styles: dict,
):
    """Convert the original contract text into styled PDF elements."""

    story = []
    index = 0

    while index < len(lines):
        line = lines[index].strip()

        # Remove the draft warning and everything following it.
        if line.startswith("LƯU Ý:"):
            break

        if not line:
            story.append(Spacer(1, 4))
            index += 1
            continue

        # The title is rendered separately below.
        if line == title:
            index += 1
            continue

        # Contract number.
        if re.match(r"^Số\s*:", line, re.IGNORECASE):
            story.append(
                Paragraph(
                    escape(line),
                    styles["contract_number"],
                )
            )
            index += 1
            continue

        # Legal basis and introductory statements.
        if line.startswith("Căn cứ"):
            story.append(
                Paragraph(
                    escape(line),
                    styles["legal_basis"],
                )
            )
            index += 1
            continue

        # Signature section: render as a two-column table.
        if _is_signature_heading(line, contract_type):
            signature_lines = []

            while index < len(lines):
                current = lines[index].strip()

                if current.startswith("LƯU Ý:"):
                    break

                if current:
                    signature_lines.append(current)

                index += 1

                if len(signature_lines) >= 3:
                    break

            signature_table = _build_signature_table(
                signature_lines,
                styles,
            )

            if signature_table:
                story.append(Spacer(1, 14))
                story.append(signature_table)

            continue

        # Main article headings.
        if _is_section_heading(line):
            story.append(
                Paragraph(
                    escape(line),
                    styles["section"],
                )
            )
            index += 1
            continue

        # Numbered subsections and lettered points.
        if _is_subsection_heading(line):
            story.append(
                Paragraph(
                    escape(line),
                    styles["subsection"],
                )
            )
            index += 1
            continue

        story.append(
            Paragraph(
                escape(line),
                styles["body"],
            )
        )
        index += 1

    return story


def generate_contract_pdf(contract_type: str, text: str) -> bytes:
    """Render a generated labor or residential lease contract into A4 PDF."""

    if contract_type not in VALID_CONTRACT_TYPES:
        raise ValueError("Unsupported contract type.")

    if not text or not text.strip():
        raise ValueError("Contract content cannot be empty.")

    # Register the shared Times New Roman font family.
    _register_fonts()

    normalized_text = _normalize_contract_text(
        text,
        contract_type,
    )

    normalized_text = normalized_text.replace(
        "\r\n",
        "\n",
    ).replace("\r", "\n")

    lines = normalized_text.split("\n")

    styles = _make_styles()

    title = _extract_title(lines, contract_type)

    organization_name = _extract_organization_name(
        lines,
        contract_type,
    )

    buffer = BytesIO()

    def add_page_number(canvas, document):
        canvas.saveState()

        canvas.setStrokeColor(LIGHT_LINE)
        canvas.setLineWidth(0.4)
        canvas.line(
            document.leftMargin,
            17 * mm,
            A4[0] - document.rightMargin,
            17 * mm,
        )

        canvas.setFont(FONT_REGULAR, 9)
        canvas.setFillColor(BLACK)
        canvas.drawCentredString(
            A4[0] / 2,
            11 * mm,
            f"Trang {document.page}",
        )

        canvas.restoreState()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=22 * mm,
        leftMargin=22 * mm,
        topMargin=18 * mm,
        bottomMargin=25 * mm,
        title=(
            "Labor Employment Contract"
            if contract_type == "labor"
            else "Residential Lease Agreement"
        ),
        author="LexGuard AI",
    )

    story = [
        _build_letterhead(
            organization_name,
            contract_type,
            styles,
        ),
        Spacer(1, 10),
        Paragraph(
            escape(title),
            styles["title"],
        ),
    ]

    story.extend(
        _build_contract_content(
            lines=lines,
            title=title,
            contract_type=contract_type,
            styles=styles,
        )
    )

    document.build(
        story,
        onFirstPage=add_page_number,
        onLaterPages=add_page_number,
    )

    pdf_bytes = buffer.getvalue()
    buffer.close()

    return pdf_bytes
