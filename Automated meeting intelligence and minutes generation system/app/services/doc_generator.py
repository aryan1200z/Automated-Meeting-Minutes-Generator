import io
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

def generate_docx(meeting_data: dict) -> io.BytesIO:
    """
    Generates a beautifully formatted Word document (.docx)
    for Minutes of Meeting (MoM) including sentiment & action items.
    """
    doc = Document()
    
    # Page setup
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.8)
        section.right_margin = Inches(0.8)
        
    # Title
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title_p.add_run("MINUTES OF MEETING (MoM)")
    title_run.font.size = Pt(20)
    title_run.font.bold = True
    title_run.font.color.rgb = RGBColor(26, 54, 93) # Deep navy
    
    # Subtitle
    sub_p = doc.add_paragraph()
    sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub_run = sub_p.add_run(meeting_data.get("title", "Project Review & Planning Meeting"))
    sub_run.font.size = Pt(13)
    sub_run.font.italic = True
    sub_run.font.color.rgb = RGBColor(74, 85, 104)
    
    doc.add_paragraph().paragraph_format.space_after = Pt(6)
    
    # Meta Information Table
    meta_table = doc.add_table(rows=4, cols=2)
    meta_table.autofit = True
    meta_data = [
        ("Meeting Date:", meeting_data.get("date_held", "Not specified")),
        ("Attendees / Participants:", ", ".join(meeting_data.get("attendees", [])) or "None identified"),
        ("Meeting Tone / Sentiment:", meeting_data.get("sentiment", "Objective / Neutral")),
        ("System Generator:", "Automated Meeting Intelligence System")
    ]
    for i, (label, val) in enumerate(meta_data):
        row = meta_table.rows[i]
        lbl_p = row.cells[0].paragraphs[0]
        lbl_r = lbl_p.add_run(label)
        lbl_r.font.bold = True
        lbl_r.font.size = Pt(10)
        lbl_r.font.color.rgb = RGBColor(43, 108, 176)
        
        val_p = row.cells[1].paragraphs[0]
        val_r = val_p.add_run(val)
        val_r.font.size = Pt(10)
        
    doc.add_paragraph().paragraph_format.space_after = Pt(10)
    
    # Helper to add section headers
    def add_heading(text):
        h = doc.add_paragraph()
        h.paragraph_format.space_before = Pt(14)
        h.paragraph_format.space_after = Pt(4)
        run = h.add_run(text)
        run.font.size = Pt(13)
        run.font.bold = True
        run.font.color.rgb = RGBColor(43, 108, 176)
        return h

    # Section 1: Executive Summary
    add_heading("1. Executive Summary")
    summary_text = meeting_data.get("summary", "No summary available.")
    p_sum = doc.add_paragraph(summary_text)
    p_sum.paragraph_format.line_spacing = 1.15

    # Section 2: Sentiment & Tone Analysis
    add_heading("2. Meeting Sentiment & Dynamics")
    sentiment_info = meeting_data.get("sentiment_details", {})
    if isinstance(sentiment_info, dict) and sentiment_info.get("summary"):
        doc.add_paragraph(sentiment_info.get("summary"))
    else:
        doc.add_paragraph(f"Overall Tone: {meeting_data.get('sentiment', 'Neutral')}")
    
    # Section 3: Action Items & Responsibilities
    add_heading("3. Action Items & Assigned Responsibilities")
    action_items = meeting_data.get("action_items", [])
    if action_items:
        for act in action_items:
            doc.add_paragraph(act, style='List Bullet')
    else:
        doc.add_paragraph("No specific action assignments detected.")
        
    # Section 4: Decisions & Agreements
    add_heading("4. Key Decisions & Agreements")
    decisions = meeting_data.get("decisions", [])
    if decisions:
        for dec in decisions:
            doc.add_paragraph(dec, style='List Bullet')
    else:
        doc.add_paragraph("No formal decisions recorded.")
        
    # Section 5: Key Dates & Deadlines
    add_heading("5. Key Dates & Deadlines")
    key_dates = meeting_data.get("key_dates", [])
    if key_dates:
        p_dates = doc.add_paragraph()
        p_dates.add_run("Mentioned Milestones / Dates: ").font.bold = True
        p_dates.add_run(", ".join(key_dates))
    else:
        doc.add_paragraph("No specific dates or deadlines flagged.")
        
    # Section 6: Full Meeting Transcript
    add_heading("6. Meeting Transcript")
    raw_tx = meeting_data.get("raw_transcript", "")
    p_tx = doc.add_paragraph(raw_tx)
    p_tx.paragraph_format.line_spacing = 1.1
    p_tx.style.font.size = Pt(9.5)
    p_tx.style.font.color.rgb = RGBColor(113, 128, 150)
    
    # Save to buffer
    target_stream = io.BytesIO()
    doc.save(target_stream)
    target_stream.seek(0)
    return target_stream


def generate_pdf(meeting_data: dict) -> io.BytesIO:
    """
    Generates a high-quality PDF report using ReportLab with sentiment details.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontSize=18,
        leading=22,
        textColor=colors.HexColor('#1A365D'),
        alignment=1, # Center
        spaceAfter=4
    )
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontSize=11,
        leading=14,
        textColor=colors.HexColor('#4A5568'),
        alignment=1,
        spaceAfter=15
    )
    h2_style = ParagraphStyle(
        'Heading2Custom',
        parent=styles['Heading2'],
        fontSize=12,
        leading=16,
        textColor=colors.HexColor('#2B6CB0'),
        spaceBefore=12,
        spaceAfter=6
    )
    body_style = ParagraphStyle(
        'BodyCustom',
        parent=styles['Normal'],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#2D3748'),
        spaceAfter=6
    )
    bullet_style = ParagraphStyle(
        'BulletCustom',
        parent=styles['Normal'],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#2D3748'),
        leftIndent=15,
        spaceAfter=4
    )
    
    elements = []
    
    # Title & Subtitle
    elements.append(Paragraph("MINUTES OF MEETING (MoM)", title_style))
    elements.append(Paragraph(meeting_data.get("title", "Project Review & Planning Meeting"), subtitle_style))
    elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#3182CE'), spaceAfter=12))
    
    # Meta Details Table
    attendees_str = ", ".join(meeting_data.get("attendees", [])) or "None identified"
    sentiment_str = meeting_data.get("sentiment", "Objective / Neutral")
    table_data = [
        [Paragraph("<b>Meeting Date:</b>", body_style), Paragraph(meeting_data.get("date_held", "Not specified"), body_style)],
        [Paragraph("<b>Participants:</b>", body_style), Paragraph(attendees_str, body_style)],
        [Paragraph("<b>Sentiment Tone:</b>", body_style), Paragraph(sentiment_str, body_style)],
        [Paragraph("<b>System:</b>", body_style), Paragraph("Automated Meeting Intelligence System", body_style)]
    ]
    t = Table(table_data, colWidths=[120, 410])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#EDF2F7')),
        ('PADDING', (0,0), (-1,-1), 6),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('LINEBELOW', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
    ]))
    elements.append(t)
    elements.append(Spacer(1, 10))
    
    # 1. Summary
    elements.append(Paragraph("1. Executive Summary", h2_style))
    elements.append(Paragraph(meeting_data.get("summary", "No summary recorded."), body_style))
    
    # 2. Sentiment Dynamics
    elements.append(Paragraph("2. Meeting Sentiment & Dynamics", h2_style))
    sentiment_info = meeting_data.get("sentiment_details", {})
    if isinstance(sentiment_info, dict) and sentiment_info.get("summary"):
        elements.append(Paragraph(sentiment_info.get("summary"), body_style))
    else:
        elements.append(Paragraph(f"Overall Tone: {sentiment_str}", body_style))

    # 3. Action Items
    elements.append(Paragraph("3. Action Items & Assigned Responsibilities", h2_style))
    action_items = meeting_data.get("action_items", [])
    if action_items:
        for act in action_items:
            elements.append(Paragraph(f"• {act}", bullet_style))
    else:
        elements.append(Paragraph("No specific action assignments detected.", body_style))
        
    # 4. Decisions
    elements.append(Paragraph("4. Key Decisions & Agreements", h2_style))
    decisions = meeting_data.get("decisions", [])
    if decisions:
        for dec in decisions:
            elements.append(Paragraph(f"• {dec}", bullet_style))
    else:
        elements.append(Paragraph("No formal decisions recorded.", body_style))
        
    # 5. Key Dates
    elements.append(Paragraph("5. Key Dates & Deadlines", h2_style))
    key_dates = meeting_data.get("key_dates", [])
    if key_dates:
        elements.append(Paragraph(f"<b>Mentioned Milestones / Dates:</b> {', '.join(key_dates)}", body_style))
    else:
        elements.append(Paragraph("No specific dates or deadlines flagged.", body_style))
        
    # 6. Transcript
    elements.append(Paragraph("6. Transcript", h2_style))
    raw_tx = meeting_data.get("raw_transcript", "")
    transcript_style = ParagraphStyle(
        'TxStyle',
        parent=styles['Normal'],
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor('#718096')
    )
    elements.append(Paragraph(raw_tx, transcript_style))
    
    doc.build(elements)
    buffer.seek(0)
    return buffer
