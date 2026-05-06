import json
from io import BytesIO
from datetime import datetime


def generate_result_pdf(submission, user):
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.lib import colors
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
            HRFlowable, KeepTogether
        )
        from reportlab.lib.enums import TA_CENTER, TA_LEFT

        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer, pagesize=A4,
            rightMargin=2*cm, leftMargin=2*cm,
            topMargin=2*cm, bottomMargin=2*cm,
        )

        GREEN = colors.HexColor('#1B5E20')
        ORANGE = colors.HexColor('#E64A19')
        LIGHT_GREEN = colors.HexColor('#E8F5E9')
        GRAY = colors.HexColor('#616161')

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'TitleStyle', parent=styles['Title'],
            textColor=GREEN, fontSize=22, spaceAfter=6,
            alignment=TA_CENTER,
        )
        subtitle_style = ParagraphStyle(
            'SubtitleStyle', parent=styles['Normal'],
            textColor=GRAY, fontSize=11, spaceAfter=4,
            alignment=TA_CENTER,
        )
        section_header_style = ParagraphStyle(
            'SectionHeader', parent=styles['Heading2'],
            textColor=GREEN, fontSize=13, spaceBefore=12, spaceAfter=4,
        )
        body_style = ParagraphStyle(
            'BodyStyle', parent=styles['Normal'],
            textColor=colors.black, fontSize=10, spaceAfter=4, leading=14,
        )

        story = []

        story.append(Paragraph("Intelligent Resume Parser", title_style))
        story.append(Paragraph("Candidate Analysis Report", subtitle_style))
        story.append(Paragraph(
            f"Generated: {datetime.utcnow().strftime('%B %d, %Y %H:%M UTC')}",
            subtitle_style
        ))
        story.append(HRFlowable(width="100%", thickness=2, color=GREEN, spaceAfter=12))

        score = submission.resume_score or 0
        match = submission.skill_match_percentage or 0
        status = submission.candidate_status or 'N/A'

        score_data = [
            ['Resume Score', 'Skill Match', 'Status'],
            [
                Paragraph(f'<b>{score:.0f}/100</b>', body_style),
                Paragraph(f'<b>{match:.1f}%</b>', body_style),
                Paragraph(f'<b>{status}</b>', body_style),
            ]
        ]
        score_table = Table(score_data, colWidths=[5.5*cm, 5.5*cm, 6.5*cm])
        score_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), GREEN),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('ROWBACKGROUNDS', (0, 1), (-1, 1), [LIGHT_GREEN]),
            ('BOX', (0, 0), (-1, -1), 1, GREEN),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(score_table)
        story.append(Spacer(1, 12))

        story.append(Paragraph("Candidate Information", section_header_style))
        story.append(HRFlowable(width="100%", thickness=1, color=ORANGE, spaceAfter=6))
        info_data = [
            ['Name:', submission.parsed_name or user.username],
            ['Username:', user.username],
            ['Email:', submission.parsed_email or user.email],
            ['Phone:', submission.parsed_phone or 'Not provided'],
            ['Submitted:', submission.created_at.strftime('%B %d, %Y') if submission.created_at else 'N/A'],
        ]
        for row in info_data:
            story.append(Paragraph(f'<b>{row[0]}</b> {row[1]}', body_style))
        story.append(Spacer(1, 8))

        story.append(Paragraph("Work Experience Summary", section_header_style))
        story.append(HRFlowable(width="100%", thickness=1, color=ORANGE, spaceAfter=6))
        exp_summary = submission.work_experience_summary or 'No work experience summary available.'
        story.append(Paragraph(exp_summary, body_style))
        story.append(Spacer(1, 8))

        try:
            skills = json.loads(submission.parsed_skills or '[]')
        except Exception:
            skills = []
        if skills:
            story.append(Paragraph("Identified Skills", section_header_style))
            story.append(HRFlowable(width="100%", thickness=1, color=ORANGE, spaceAfter=6))
            story.append(Paragraph(' | '.join(skills), body_style))
            story.append(Spacer(1, 8))

        try:
            education = json.loads(submission.parsed_education or '[]')
        except Exception:
            education = []
        if education:
            story.append(Paragraph("Education", section_header_style))
            story.append(HRFlowable(width="100%", thickness=1, color=ORANGE, spaceAfter=6))
            for edu in education:
                story.append(Paragraph(f'• {edu}', body_style))
            story.append(Spacer(1, 8))

        try:
            certs = json.loads(submission.parsed_certifications or '[]')
        except Exception:
            certs = []
        if certs:
            story.append(Paragraph("Certifications", section_header_style))
            story.append(HRFlowable(width="100%", thickness=1, color=ORANGE, spaceAfter=6))
            for cert in certs:
                story.append(Paragraph(f'• {cert}', body_style))
            story.append(Spacer(1, 8))

        try:
            recs = json.loads(submission.recommended_jobs or '[]')
        except Exception:
            recs = []
        if recs:
            story.append(Paragraph("Recommended Jobs", section_header_style))
            story.append(HRFlowable(width="100%", thickness=1, color=ORANGE, spaceAfter=6))
            rec_data = [['Job Title', 'Match %']]
            for rec in recs:
                rec_data.append([rec.get('title', ''), f"{rec.get('match', 0):.1f}%"])
            rec_table = Table(rec_data, colWidths=[12*cm, 5.5*cm])
            rec_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), GREEN),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('ALIGN', (1, 0), (1, -1), 'CENTER'),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, LIGHT_GREEN]),
                ('BOX', (0, 0), (-1, -1), 1, GREEN),
                ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.lightgrey),
                ('TOPPADDING', (0, 0), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ]))
            story.append(rec_table)

        story.append(Spacer(1, 16))
        story.append(HRFlowable(width="100%", thickness=1, color=GRAY, spaceAfter=4))
        story.append(Paragraph(
            "Intelligent Resume Parser — Powered by Cohere & Hugging Face | Wellspring University 2026",
            ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8, textColor=GRAY, alignment=TA_CENTER)
        ))

        doc.build(story)
        buffer.seek(0)
        return buffer

    except ImportError:
        buffer = BytesIO()
        content = f"""INTELLIGENT RESUME PARSER - CANDIDATE REPORT
=====================================================
Candidate: {submission.parsed_name or 'N/A'}
Email: {submission.parsed_email or 'N/A'}
Phone: {submission.parsed_phone or 'N/A'}
Resume Score: {submission.resume_score or 0:.0f}/100
Skill Match: {submission.skill_match_percentage or 0:.1f}%
Status: {submission.candidate_status or 'N/A'}

Work Experience Summary:
{submission.work_experience_summary or 'N/A'}

Generated: {datetime.utcnow().strftime('%B %d, %Y')}
""".encode('utf-8')
        buffer.write(content)
        buffer.seek(0)
        return buffer
