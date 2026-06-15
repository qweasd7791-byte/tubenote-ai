# 현재 AI 결과를 summary.pdf 파일로 저장해주는 함수

from reportlab.platypus import SimpleDocTemplate
from reportlab.platypus import Paragraph
from reportlab.platypus import Spacer

from reportlab.lib.styles import getSampleStyleSheet

def create_pdf(summary, notes):

    doc = SimpleDocTemplate(
        "summary.pdf"
    )

    styles = getSampleStyleSheet()

    story = []

    title = Paragraph(
        "TubeNote AI Summary",
        styles['Title']
    )

    story.append(title)

    story.append(
        Spacer(1, 20)
    )

    summary_text = Paragraph(
        summary.replace("\n", "<br/>"),
        styles['BodyText']
    )

    story.append(summary_text)

    story.append(
        Spacer(1, 20)
    )

    notes_text = Paragraph(
        notes.replace("\n", "<br/>"),
        styles['BodyText']
    )

    story.append(notes_text)

    doc.build(story)