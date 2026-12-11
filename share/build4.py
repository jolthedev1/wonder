import re, textwrap
from PIL import Image as PI, ImageDraw, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak
F = "/System/Library/Fonts/Helvetica.ttc"
def font(n, b=False): return ImageFont.truetype(F, n, index=1 if b else 0)
INKc, CREAM, GREEN, SAND, RUST = (30,44,34), (250,246,236), (214,226,214), (243,234,216), (190,110,70)
def canvas(w, h): im = PI.new("RGB", (w, h), "white"); return im, ImageDraw.Draw(im)
def box(d, x, y, w, h, title, sub="", fill=SAND, tf=22, sf=16):
    d.rounded_rectangle([x, y, x+w, y+h], 14, fill=fill, outline=INKc, width=2)
    d.text((x+w/2, y+(26 if sub else h/2)), title, font=font(tf, True), fill=INKc, anchor="mm")
    for i, ln in enumerate(textwrap.wrap(sub, max(12, int(w/9.5)))[:5]): d.text((x+w/2, y+58+i*21), ln, font=font(sf), fill=INKc, anchor="mm")
def arrow(d, a, b, col=INKc):
    d.line([a, b], fill=col, width=3); import math
    ang = math.atan2(b[1]-a[1], b[0]-a[0])
    for s in (-0.45, 0.45): d.line([b, (b[0]-16*math.cos(ang+s), b[1]-16*math.sin(ang+s))], fill=col, width=3)

def d_arch():
    im, d = canvas(1500, 1010)
    box(d, 40, 30, 1420, 80, "OWNER  (Wonder HQ + Review Pack: approvals bound to exact asset versions)", fill=GREEN, tf=24)
    box(d, 40, 150, 440, 150, "MEMORY (taste.retrieve)", "brand, owner refs + reasons, CC0 refs, decisions, results, performance; cached embeddings", fill=SAND)
    box(d, 530, 150, 440, 150, "EXECUTIVE CREATIVE DIRECTOR", "gates G0-G4 as plain functions; may reject all; commissions revisions at any level", fill=SAND)
    box(d, 1020, 150, 440, 150, "CREW + MODELS (crew.json)", "capabilities, price, licence, measured reliability; route by task, medium, tier; critic = other family", fill=SAND)
    box(d, 40, 350, 1420, 120, "PRODUCTION LOOP  build.refine()", "brief -> 3 cheap drafts -> deterministic QC -> blind read -> idea verdict -> <=2 interventions -> one compare -> keep best (all versioned in the store)", fill=GREEN, tf=24)
    names = ["Photo", "Illustration\n+ type", "Apparel\n+ viz", "Barrier", "Film", "Sound", "Writing", "Publication\ndesign"]
    for i, n in enumerate(names): box(d, 40+i*178, 520, 160, 90, n.replace("\n", " "), fill=SAND, tf=17)
    box(d, 40, 660, 700, 110, "DETERMINISTIC TOOLS (local, $0)", "brand lettering, finishing recipes, technique quantiser, composite/mockup, barrier slicer, grid, vectorize, ffmpeg mix, QC checks", fill=SAND)
    box(d, 780, 660, 680, 110, "STORE (build graph, plain files)", "asset.json + immutable versions stamped with parent versions; decisions.jsonl; rights + provenance", fill=SAND)
    box(d, 40, 810, 1420, 90, "ASSEMBLE -> Review Pack -> commercial prep (Shopify payload, Apliiq link) -> publication engine (dry-run until authorised)", fill=GREEN, tf=21)
    box(d, 40, 925, 1420, 60, "GUARD + LEDGER: worst-case reservation, edition/department/asset tags, estimated vs measured cost, failed calls recorded", fill=(235,205,190), tf=19)
    for x in (260, 750, 1240): arrow(d, (x, 300), (x, 350))
    arrow(d, (750, 470), (750, 520)); arrow(d, (750, 610), (750, 660)); arrow(d, (390, 770), (390, 810)); arrow(d, (750, 110), (750, 150))
    im.save("share/diag/arch.png")

def d_flow():
    im, d = canvas(1500, 760)
    steps = [("Origination", "150-300 premises, 3 families, many methods", SAND), ("G0 Select", "dedupe, diversity, pairwise; may reject all", GREEN), ("G1 World", "premise, logic, 8-16 pieces, apparel; ECD judges proposition", GREEN), ("G2 Art direction", "3 divergent identities, mood frames", GREEN), ("OWNER", "top 1-3 proposals + audit sample", (235,205,190))]
    for i, (t, s, c) in enumerate(steps):
        x = 30 + i*292; box(d, x, 40, 262, 170, t, s, fill=c, tf=21, sf=15)
        if i: arrow(d, (x-30, 125), (x, 125))
    steps2 = [("G3 Variety plan", "code samples tuple per piece: medium, scale, model, palette, recipe", SAND), ("Production loops", "photo, illustration, apparel, film, sound, writing, barrier", SAND), ("Department review", "contact-sheet sameness + gaps", SAND), ("G4 Edition", "magazine test + ECD decision", GREEN), ("Review Pack", "real media, supplier status, packages", (235,205,190))]
    for i, (t, s, c) in enumerate(steps2):
        x = 30 + i*292; box(d, x, 300, 262, 170, t, s, fill=c, tf=21, sf=15)
        if i: arrow(d, (x-30, 385), (x, 385))
    arrow(d, (1306, 210), (1306, 255)); d.line([(1306, 255), (160, 255)], fill=INKc, width=3); arrow(d, (160, 255), (160, 300))
    d.text((730, 240), "owner picks one edition", font=font(16), fill=INKc, anchor="mm")
    steps3 = [("Owner approves / refines", "per asset; rebuild plan + cost shown first", (235,205,190)), ("Commercial prep", "owner links Apliiq-created Shopify products", SAND), ("Publication", "canary post, then approved schedule", SAND), ("Learning", "decisions, costs, predicted vs observed", GREEN)]
    for i, (t, s, c) in enumerate(steps3):
        x = 30 + i*365; box(d, x, 560, 335, 150, t, s, fill=c, tf=21, sf=15)
        if i: arrow(d, (x-30, 635), (x, 635))
    arrow(d, (1306, 470), (1306, 515)); d.line([(1306, 515), (190, 515)], fill=INKc, width=3); arrow(d, (190, 515), (190, 560))
    d.text((60, 740), "Failure at any gate: reject-all, one more round, or stop. Money is spent late, after the owner chooses.", font=font(17), fill=INKc, anchor="lm")
    im.save("share/diag/flow.png")

def d_loop():
    im, d = canvas(1500, 820)
    box(d, 40, 40, 300, 110, "Brief", "inside the sampled tuple", fill=SAND, tf=22)
    box(d, 400, 40, 300, 110, "3 cheap drafts", "reference-conditioned", fill=SAND, tf=22)
    box(d, 760, 40, 300, 110, "Deterministic QC", "free checks first", fill=SAND, tf=22)
    box(d, 1120, 40, 340, 110, "Blind read (cheap)", "caption, stop-scroll, cliche", fill=SAND, tf=22)
    for x in (340, 700, 1060): arrow(d, (x, 95), (x+60, 95))
    box(d, 40, 230, 420, 120, "Idea verdict (full critic, finalists only)", "quotes evidence; lists PROTECT items", fill=GREEN, tf=19)
    d.line([(1290, 150), (1290, 172)], fill=INKc, width=3); d.line([(1290, 172), (250, 172)], fill=INKc, width=3); arrow(d, (250, 172), (250, 230))
    box(d, 540, 210, 280, 80, "KEEP-IDEA", "", fill=SAND, tf=22); box(d, 540, 310, 280, 80, "REPLACE-IDEA", "new brief, back to drafts", fill=SAND, tf=20); box(d, 540, 410, 280, 80, "KILL", "slot dropped", fill=(235,205,190), tf=22)
    for y in (250, 350, 450): arrow(d, (460, 290), (540, y))
    box(d, 900, 190, 560, 140, "Interventions (max 2)", "deterministic fix | targeted edit | change references/medium/model | recrop with layout | restyle", fill=SAND, tf=22)
    arrow(d, (820, 250), (900, 250))
    box(d, 900, 380, 560, 110, "One compare", "asks about the property changed; order-flip = tie, keep both; PROTECT must survive", fill=GREEN, tf=21)
    arrow(d, (1180, 330), (1180, 380))
    box(d, 900, 540, 560, 130, "Keep best version", "replaces the incumbent only on evidence; full history kept", fill=GREEN, tf=22)
    arrow(d, (1180, 490), (1180, 540))
    box(d, 40, 540, 820, 130, "Stop rules", "accept bar met | 2 interventions used | gain below threshold | critic spend > 40% of generation spend | ECD review after 2 failed redirects: weak concepts are not rescued with money", fill=(235,205,190), tf=22)
    d.text((40, 780), "Cheap draws + a good pick beat expensive repair. Critics choose; they do not prescribe.", font=font(18), fill=INKc, anchor="lm")
    im.save("share/diag/loop.png")
d_arch(); d_flow(); d_loop()

INK=colors.HexColor("#1e2c22"); MUTE=colors.HexColor("#6f6a5c")
H1=ParagraphStyle("h1",fontName="Times-BoldItalic",fontSize=24,leading=28,textColor=INK,spaceAfter=6)
H2=ParagraphStyle("h2",fontName="Times-BoldItalic",fontSize=15,leading=19,textColor=INK,spaceBefore=11,spaceAfter=3)
B=ParagraphStyle("b",fontName="Times-Roman",fontSize=10,leading=13.4,spaceAfter=4)
L=ParagraphStyle("l",parent=B,leftIndent=12,bulletIndent=2,spaceAfter=2)
W=A4[0]-32*mm
def inline(t):
    t=t.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
    t=re.sub(r"\*\*(.+?)\*\*",r"<b>\1</b>",t); t=re.sub(r"`(.+?)`",r"<font name=Courier size=9>\1</font>",t); return t
def img(p):
    w,h=PI.open(p).size; return Image(p,width=W,height=W*h/w)
def tbl(rows):
    n=len(rows[0]); cw=[W*0.36,W*0.64] if n==2 else [W/n]*n
    t=Table([[Paragraph(inline(c),ParagraphStyle("c",fontName="Helvetica-Bold" if i==0 else "Helvetica",fontSize=8,leading=10)) for c in r] for i,r in enumerate(rows)],colWidths=cw,repeatRows=1)
    t.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP"),("LINEBELOW",(0,0),(-1,-1),.25,colors.HexColor("#cdbf9f")),("BACKGROUND",(0,0),(-1,0),colors.HexColor("#f3ead8"))])); return t
DI={"architecture":"share/diag/arch.png","workflow":"share/diag/flow.png","loop":"share/diag/loop.png"}
st=[Paragraph("Wonder. Complete production engine: proposal for approval",H1),Paragraph("11 December 2026. Refined after three independent critiques. No spend, deployment, account creation, supplier contact or publication has occurred or is proposed here. Full text: knowledge/proposal-engine.md.",ParagraphStyle("s",fontName="Helvetica",fontSize=8.5,leading=11,textColor=MUTE,spaceAfter=8))]
lines=open("knowledge/proposal-engine.md").read().splitlines(); i=0; tab=[]
def flush():
    global tab
    if tab: st.append(tbl(tab)); st.append(Spacer(1,5)); tab=[]
for ln in lines[1:]:
    if ln.startswith("|"):
        if set(ln.replace("|","").strip())<=set("-"): continue
        tab.append([c.strip() for c in ln.strip().strip("|").split("|")]); continue
    flush()
    m=re.match(r"!\[\[diagram:(\w+)\]\]",ln)
    if m: st.append(img(DI[m.group(1)])); st.append(Spacer(1,5)); continue
    if ln.startswith("## "): st.append(Paragraph(inline(ln[3:]),H2))
    elif re.match(r"^(- |\d+\. )",ln): st.append(Paragraph(inline(re.sub(r"^(- |\d+\. )","",ln)),L,bulletText="•" if ln.startswith("- ") else ln.split(".")[0]+"."))
    elif ln.strip(): st.append(Paragraph(inline(ln),B))
flush()
SimpleDocTemplate("share/wonder-engine-proposal.pdf",pagesize=A4,leftMargin=16*mm,rightMargin=16*mm,topMargin=14*mm,bottomMargin=14*mm,title="Wonder complete production engine proposal").build(st)
