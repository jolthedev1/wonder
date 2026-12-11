import re, sys
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
src, out = sys.argv[1], sys.argv[2]
B = ParagraphStyle("b", fontName="Helvetica", fontSize=9.5, leading=13, spaceAfter=5)
H1 = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=18, leading=22, spaceAfter=8)
H2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=12, leading=15, spaceBefore=8, spaceAfter=4)
def inl(t): return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t.replace("&", "&amp;").replace("<", "&lt;"))
st, rows = [], []
def flush():
    global rows
    if rows:
        t = Table([[Paragraph(inl(c.strip()), B) for c in r] for r in rows], colWidths=[85*mm, 70*mm, 25*mm]); t.setStyle(TableStyle([("GRID", (0,0), (-1,-1), .4, colors.grey), ("BACKGROUND", (0,0), (-1,0), colors.whitesmoke), ("VALIGN", (0,0), (-1,-1), "TOP")])); st.append(t); rows = []
for ln in open(src).read().splitlines():
    if ln.startswith("|"):
        if set(ln) <= set("|- "): continue
        rows.append(ln.strip("|").split("|")); continue
    flush()
    if ln.startswith("# "): st.append(Paragraph(inl(ln[2:]), H1))
    elif ln.startswith("## "): st.append(Paragraph(inl(ln[3:]), H2))
    elif re.match(r"^(\d+\. )", ln): st.append(Paragraph(inl(re.sub(r"^\d+\. ", "", ln)), B, bulletText=ln.split(".")[0] + "."))
    elif ln.strip(): st.append(Paragraph(inl(ln), B))
flush()
SimpleDocTemplate(out, pagesize=A4, leftMargin=18*mm, rightMargin=18*mm, topMargin=16*mm, bottomMargin=16*mm, title="Wonder engine implementation report").build(st)
