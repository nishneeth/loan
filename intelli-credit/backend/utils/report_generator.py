from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import RGBColor
from datetime import datetime
import os

def create_word_cam(cam_text, scoring_result, company_name):
    try:
        doc = Document()
        # Title
        title = doc.add_heading('CREDIT APPRAISAL MEMO', 0)
        title.bold = True
        title.font.size = Pt(24)
        # Subtitle
        subtitle = doc.add_paragraph(f"{company_name} - {datetime.now().strftime('%d-%b-%Y')}")
        subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
        # Horizontal line
        doc.add_paragraph('-' * 60)
        # Five Cs score table
        table = doc.add_table(rows=7, cols=4)
        table.style = 'Table Grid'
        table.allow_autofit = True
        headers = ['Parameter', 'Max Score', 'Score', 'Status']
        for i, header in enumerate(headers):
            table.cell(0, i).text = header
        five_cs = [
            ('Character', 25, scoring_result.get('character', 0)),
            ('Capacity', 25, scoring_result.get('capacity', 0)),
            ('Capital', 20, scoring_result.get('capital', 0)),
            ('Collateral', 20, scoring_result.get('collateral', 0)),
            ('Conditions', 10, scoring_result.get('conditions', 0)),
        ]
        total_score = scoring_result.get('total_score', 0)
        for idx, (param, max_score, score) in enumerate(five_cs, start=1):
            table.cell(idx, 0).text = param
            table.cell(idx, 1).text = str(max_score)
            table.cell(idx, 2).text = str(score)
            pct = score / max_score if max_score else 0
            status = 'Good' if pct > 0.75 else ('Risk' if pct < 0.5 else 'Average')
            table.cell(idx, 3).text = status
            # Color row
            for col in range(4):
                cell = table.cell(idx, col)
                if pct < 0.5:
                    cell.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 0, 0)
                elif pct > 0.75:
                    cell.paragraphs[0].runs[0].font.color.rgb = RGBColor(0, 128, 0)
        # Total row
        table.cell(6, 0).text = 'TOTAL'
        table.cell(6, 1).text = '100'
        table.cell(6, 2).text = str(total_score)
        table.cell(6, 3).text = scoring_result.get('decision', '')
        # Parse cam_text by sections (split on numbered headings)
        sections = cam_text.split('\n')
        for section in sections:
            if section.strip().startswith(('1.', '2.', '3.', '4.', '5.', '6.')):
                doc.add_heading(section.strip(), level=2)
            else:
                doc.add_paragraph(section.strip())
        # Decision box
        decision = scoring_result.get('decision', '').upper()
        doc.add_paragraph(f"DECISION: {decision}", style='Intense Quote')
        # Save file
        filename = f"CAM_{company_name}_{datetime.now().strftime('%Y%m%d')}.docx"
        output_path = os.path.join('backend', 'outputs', filename)
        doc.save(output_path)
        return output_path
    except Exception as e:
        print(f"Word CAM generation failed: {e}")
        return None
