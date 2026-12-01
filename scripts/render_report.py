import re, html
import reportlab
from reportlab import rl_config
rl_config.invariant = 1
from pathlib import Path
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Preformatted, KeepTogether
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
pdfmetrics.registerFont(TTFont('Arial', str(Path(reportlab.__file__).parent / 'fonts' / 'Vera.ttf')))
pdfmetrics.registerFont(TTFont('ArialBold', str(Path(reportlab.__file__).parent / 'fonts' / 'VeraBd.ttf')))
pdfmetrics.registerFontFamily('Arial',normal='Arial',bold='ArialBold',italic='Arial',boldItalic='ArialBold')
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='ReportBody',fontName='Arial',fontSize=9.2,leading=13,spaceAfter=7))
styles.add(ParagraphStyle(name='ReportTitle',fontName='ArialBold',fontSize=19,leading=24,spaceAfter=13,textColor=colors.HexColor('#102744')))
styles.add(ParagraphStyle(name='ReportHead',fontName='ArialBold',fontSize=12,leading=15,spaceBefore=11,spaceAfter=6,keepWithNext=True,textColor=colors.HexColor('#153b5b')))
styles.add(ParagraphStyle(name='ReportCell',fontName='Arial',fontSize=8,leading=10.4,spaceAfter=0))
styles.add(ParagraphStyle(name='ReportCode',fontName='Courier',fontSize=8,leading=10,spaceBefore=5,spaceAfter=9))
def markup(s):
 s=html.escape(s.strip()).replace('  ',' ')
 s=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',s)
 s=re.sub(r'`([^`]+)`',r'<font name="Courier">\1</font>',s)
 return s
ROOT = Path(__file__).resolve().parent.parent
lines=(ROOT / 'docs/final-report.md').read_text(encoding='utf-8').splitlines(); flow=[]; i=0
while i<len(lines):
 line=lines[i].strip()
 if not line: i+=1; continue
 if line.startswith('```'):
  i+=1; chunk=[]
  while i<len(lines) and not lines[i].startswith('```'): chunk.append(lines[i].replace('↓', '|').replace('→', '->')); i+=1
  flow.append(Preformatted('\n'.join(chunk),styles['ReportCode'])); i+=1; continue
 if line.startswith('|'):
  rows=[]
  while i<len(lines) and lines[i].strip().startswith('|'):
   cells=[x.strip() for x in lines[i].strip().strip('|').split('|')]; i+=1
   if all(re.fullmatch(r'[-: ]+',x) for x in cells): continue
   rows.append([Paragraph(markup(x),styles['ReportCell']) for x in cells])
  table=Table(rows,colWidths=[64*mm,114*mm],repeatRows=1,hAlign='LEFT')
  table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#dfeaf2')),('GRID',(0,0),(-1,-1),.35,colors.HexColor('#c2d0dc')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)])); flow.extend([table,Spacer(1,6)]); continue
 if line.startswith('# '): flow.append(Paragraph(markup(line[2:]),styles['ReportTitle'])); i+=1; continue
 if line.startswith('## '): flow.append(Paragraph(markup(line[3:]),styles['ReportHead'])); i+=1; continue
 if line.startswith(('- ','1. ','2. ','3. ','4. ','5. ')):
  flow.append(Paragraph(markup(line),styles['ReportBody'])); i+=1; continue
 chunk=[line]; i+=1
 while i<len(lines) and lines[i].strip() and not lines[i].startswith(('#','|','```','- ','1. ','2. ','3. ','4. ','5. ')):
  chunk.append(lines[i].strip()); i+=1
 flow.append(Paragraph(markup(' '.join(chunk)),styles['ReportBody']))
def footer(canvas,doc):
 canvas.setFont('Arial',8); canvas.setFillColor(colors.HexColor('#5a6c7d')); canvas.drawString(16*mm,12*mm,'Portfolio Lab | Draft for team review'); canvas.drawRightString(194*mm,12*mm,str(doc.page))
SimpleDocTemplate(str(ROOT / 'docs/final-report.pdf'),pagesize=(210*mm,297*mm),leftMargin=16*mm,rightMargin=16*mm,topMargin=17*mm,bottomMargin=19*mm,title='Stock Portfolio Suggestion Engine - Final Project Report').build(flow,onFirstPage=footer,onLaterPages=footer)
