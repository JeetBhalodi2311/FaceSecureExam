"""
Convert markdown explanation to PDF using reportlab
Simpler approach without external dependencies
"""
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, Preformatted
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.lib import colors
from pathlib import Path
import re

# File paths
md_file = r"C:\Users\ASUS\.gemini\antigravity\brain\55b5992d-cd7b-47d9-b78c-47a98def705d\project_explanation.md"
output_pdf = r"C:\Users\ASUS\OneDrive\Desktop\FaceSecure Exam\FaceSecure_Project_Explanation.pdf"

print("Reading markdown file...")
with open(md_file, 'r', encoding='utf-8') as f:
    content = f.read()

# Create PDF
print("Creating PDF...")
doc = SimpleDocTemplate(output_pdf, pagesize=A4,
                        rightMargin=72, leftMargin=72,
                        topMargin=72, bottomMargin=18)

# Container for the 'Flowable' objects
elements = []

# Define styles
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name='Justify', alignment=TA_JUSTIFY))

# Custom styles
title_style = ParagraphStyle(
    'CustomTitle',
    parent=styles['Heading1'],
    fontSize=24,
    textColor=colors.HexColor('#2c3e50'),
    spaceAfter=30,
    alignment=TA_CENTER,
    fontName='Helvetica-Bold'
)

heading1_style = ParagraphStyle(
    'CustomHeading1',
    parent=styles['Heading1'],
    fontSize=18,
    textColor=colors.HexColor('#2980b9'),
    spaceAfter=12,
    spaceBefore=12,
    fontName='Helvetica-Bold'
)

heading2_style = ParagraphStyle(
    'CustomHeading2',
    parent=styles['Heading2'],
    fontSize=14,
    textColor=colors.HexColor('#16a085'),
    spaceAfter=10,
    spaceBefore=10,
    fontName='Helvetica-Bold'
)

heading3_style = ParagraphStyle(
    'CustomHeading3',
    parent=styles['Heading3'],
    fontSize=12,
    textColor=colors.HexColor('#27ae60'),
    spaceAfter=8,
    spaceBefore=8,
    fontName='Helvetica-Bold'
)

normal_style = ParagraphStyle(
    'CustomNormal',
    parent=styles['Normal'],
    fontSize=10,
    leading=14,
    alignment=TA_LEFT
)

code_style = ParagraphStyle(
    'Code',
    parent=styles['Code'],
    fontSize=8,
    leading=10,
    fontName='Courier',
    leftIndent=20,
    backgroundColor=colors.HexColor('#f4f4f4')
)

blockquote_style = ParagraphStyle(
    'BlockQuote',
    parent=styles['Normal'],
    fontSize=10,
    leftIndent=20,
    rightIndent=20,
    textColor=colors.HexColor('#555555'),
    borderColor=colors.HexColor('#3498db'),
    borderWidth=2,
    borderPadding=10,
    backColor=colors.HexColor('#f0f7fb')
)

# Parse markdown and convert to PDF elements
lines = content.split('\n')
i = 0
in_code_block = False
code_buffer = []
in_table = False
table_buffer = []

def clean_markdown(text):
    """Remove markdown formatting for PDF"""
    # Remove image syntax
    text = re.sub(r'!\[.*?\]\(.*?\)', '', text)
    # Bold
    text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
    # Italic
    text = re.sub(r'\*(.*?)\*', r'<i>\1</i>', text)
    # Inline code
    text = re.sub(r'`([^`]+)`', r'<font face="Courier" color="#c7254e">\1</font>', text)
    # Links
    text = re.sub(r'\[(.*?)\]\(.*?\)', r'\1', text)
    return text

while i < len(lines):
    line = lines[i]
    
    # Skip mermaid diagrams
    if line.strip().startswith('```mermaid'):
        while i < len(lines) and not lines[i].strip() == '```':
            i += 1
        i += 1
        continue
    
    # Code blocks
    if line.strip().startswith('```'):
        if in_code_block:
            # End of code block
            code_text = '\n'.join(code_buffer)
            if code_text.strip():
                elements.append(Preformatted(code_text, code_style))
                elements.append(Spacer(1, 0.2*inch))
            code_buffer = []
            in_code_block = False
        else:
            # Start of code block
            in_code_block = True
        i += 1
        continue
    
    if in_code_block:
        code_buffer.append(line)
        i += 1
        continue
    
    # Main title (# )
    if line.startswith('# '):
        text = clean_markdown(line[2:].strip())
        if text:
            if len(elements) > 0:  # Add page break before new sections (except first)
                elements.append(PageBreak())
            elements.append(Paragraph(text, title_style))
            elements.append(Spacer(1, 0.3*inch))
    
    # Heading 1 (## )
    elif line.startswith('## '):
        text = clean_markdown(line[3:].strip())
        if text:
            elements.append(Paragraph(text, heading1_style))
            elements.append(Spacer(1, 0.1*inch))
    
    # Heading 2 (### )
    elif line.startswith('### '):
        text = clean_markdown(line[4:].strip())
        if text:
            elements.append(Paragraph(text, heading2_style))
            elements.append(Spacer(1, 0.08*inch))
    
    # Heading 3 (#### )
    elif line.startswith('#### '):
        text = clean_markdown(line[5:].strip())
        if text:
            elements.append(Paragraph(text, heading3_style))
            elements.append(Spacer(1, 0.05*inch))
    
    # Horizontal rule
    elif line.strip() == '---':
        elements.append(Spacer(1, 0.2*inch))
    
    # Blockquote
    elif line.startswith('>'):
        text = clean_markdown(line[1:].strip())
        if text:
            elements.append(Paragraph(text, blockquote_style))
            elements.append(Spacer(1, 0.1*inch))
    
    # Bullet points
    elif line.strip().startswith(('-', '*', '•')) and not line.startswith('---'):
        text = clean_markdown(line.strip()[1:].strip())
        if text:
            text = '• ' + text
            elements.append(Paragraph(text, normal_style))
    
    # Numbered lists
    elif re.match(r'^\d+\.', line.strip()):
        text = clean_markdown(line.strip())
        if text:
            elements.append(Paragraph(text, normal_style))
    
    # Tables (simple detection)
    elif '|' in line and line.strip():
        if not in_table:
            in_table = True
            table_buffer = []
        table_buffer.append(line)
        # Check if next line is also table
        if i + 1 >= len(lines) or '|' not in lines[i + 1]:
            # End of table
            if len(table_buffer) > 2:  # Has header and at least one row
                # Parse table
                table_data = []
                for row in table_buffer:
                    if '|' in row and not all(c in '|-: ' for c in row):
                        cells = [cell.strip() for cell in row.split('|')[1:-1]]
                        table_data.append([clean_markdown(cell) for cell in cells])
                
                if table_data:
                    # Create table
                    t = Table(table_data)
                    t.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3498db')),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, 0), 10),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black),
                        ('FONTSIZE', (0, 1), (-1, -1), 9),
                    ]))
                    elements.append(t)
                    elements.append(Spacer(1, 0.2*inch))
            in_table = False
            table_buffer = []
    
    # Normal paragraph
    elif line.strip():
        text = clean_markdown(line.strip())
        if text and not text.startswith('---'):
            elements.append(Paragraph(text, normal_style))
            elements.append(Spacer(1, 0.1*inch))
    
    # Empty line - add small space
    else:
        if elements and not isinstance(elements[-1], Spacer):
            elements.append(Spacer(1, 0.05*inch))
    
    i += 1

# Build PDF
print("Building PDF document...")
doc.build(elements)

file_size = Path(output_pdf).stat().st_size / 1024
print(f"\n✅ PDF successfully created!")
print(f"📁 Location: {output_pdf}")
print(f"📄 File size: {file_size:.2f} KB")
print(f"\nYou can now open the PDF file and save it anywhere you like!")
