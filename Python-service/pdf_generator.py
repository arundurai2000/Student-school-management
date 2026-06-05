from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _format_value(value):
    if value is None:
        return "N/A"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    return str(value)


def _build_section(title, rows, styles):
    elements = [
        Paragraph(title, styles["SectionHeading"]),
        Spacer(1, 0.15 * inch),
    ]

    table = Table(rows, colWidths=[2.2 * inch, 4.3 * inch])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f5f5f5")),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#333333")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (1, 0), (1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#dddddd")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(table)
    elements.append(Spacer(1, 0.25 * inch))
    return elements


def generate_student_report_pdf(student):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )

    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="ReportTitle",
            parent=styles["Heading1"],
            fontSize=20,
            textColor=colors.HexColor("#1a237e"),
            spaceAfter=12,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SectionHeading",
            parent=styles["Heading2"],
            fontSize=13,
            textColor=colors.HexColor("#283593"),
            spaceAfter=6,
        )
    )

    story = [
        Paragraph("Student Report", styles["ReportTitle"]),
        Paragraph(
            f"Generated for: <b>{_format_value(student.get('name'))}</b>",
            styles["Normal"],
        ),
        Spacer(1, 0.3 * inch),
    ]

    story.extend(
        _build_section(
            "Basic Information",
            [
                ["Student ID", _format_value(student.get("id"))],
                ["Name", _format_value(student.get("name"))],
                ["Email", _format_value(student.get("email"))],
                ["System Access", _format_value(student.get("systemAccess"))],
                ["Reporter", _format_value(student.get("reporterName"))],
            ],
            styles,
        )
    )

    story.extend(
        _build_section(
            "Personal Information",
            [
                ["Gender", _format_value(student.get("gender"))],
                ["Date of Birth", _format_value(student.get("dob"))],
                ["Phone", _format_value(student.get("phone"))],
            ],
            styles,
        )
    )

    story.extend(
        _build_section(
            "Academic Information",
            [
                ["Class", _format_value(student.get("class"))],
                ["Section", _format_value(student.get("section"))],
                ["Roll Number", _format_value(student.get("roll"))],
                ["Admission Date", _format_value(student.get("admissionDate"))],
            ],
            styles,
        )
    )

    story.extend(
        _build_section(
            "Parents & Guardian",
            [
                ["Father's Name", _format_value(student.get("fatherName"))],
                ["Father's Phone", _format_value(student.get("fatherPhone"))],
                ["Mother's Name", _format_value(student.get("motherName"))],
                ["Mother's Phone", _format_value(student.get("motherPhone"))],
                ["Guardian's Name", _format_value(student.get("guardianName"))],
                ["Guardian's Phone", _format_value(student.get("guardianPhone"))],
                ["Relation of Guardian", _format_value(student.get("relationOfGuardian"))],
            ],
            styles,
        )
    )

    story.extend(
        _build_section(
            "Address",
            [
                ["Current Address", _format_value(student.get("currentAddress"))],
                ["Permanent Address", _format_value(student.get("permanentAddress"))],
            ],
            styles,
        )
    )

    doc.build(story)
    buffer.seek(0)
    return buffer
