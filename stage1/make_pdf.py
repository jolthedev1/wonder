"""Build a shareable PDF of the Stage 1 bake-off (images, prompts, critic findings, costs) for another AI agent."""
import json
from pathlib import Path
from PIL import Image
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as RLImage, Table, TableStyle, PageBreak, KeepTogether

ROOT = Path(__file__).resolve().parent.parent
ED = ROOT / "editions" / "bakeoff-1"
D = ROOT / "dist"
OUT = D / "Wonder_Stage1_Bakeoff.pdf"
THUMBS = D / "pdf_thumbs"
THUMBS.mkdir(parents=True, exist_ok=True)
ed = json.loads((ED / "edition.json").read_text())


def clean(t):  # built-in PDF fonts are Latin-1; keep text safe
    t = str(t or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("—", " - ").replace("–", "-").replace("→", "->")
    return t.encode("cp1252", "replace").decode("cp1252").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Title"], fontName="Times-Roman", fontSize=26, alignment=0, spaceAfter=6)
H2 = ParagraphStyle("H2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=11, textColor=colors.HexColor("#1d3b2f"), spaceBefore=10, spaceAfter=4)
B = ParagraphStyle("B", parent=ss["BodyText"], fontName="Times-Roman", fontSize=10.5, leading=14)
S = ParagraphStyle("S", parent=B, fontName="Helvetica", fontSize=8, leading=10, textColor=colors.HexColor("#555555"))
C = ParagraphStyle("C", parent=B, fontSize=9.5, leading=12.5, leftIndent=8, borderPadding=(2, 2, 2, 6))


def thumb(rel, maxedge=900):
    src = ED / rel
    if src.suffix == ".svg":
        src = Path(str(src) + ".png")
    im = Image.open(src).convert("RGB")
    s = maxedge / max(im.size)
    if s < 1:
        im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    p = THUMBS / (Path(rel).stem + ".jpg")
    im.save(p, quality=80)
    return p, im.size


def pic(rel, width):
    p, (w, h) = thumb(rel)
    return RLImage(str(p), width=width, height=width * h / w)


def short(m):
    return m.split("/")[-1]


story = []
story += [Paragraph("Wonder: Stage 1 model and creative bake-off", H1),
          Paragraph("Shareable record of real outputs, independent critic judgments and spend. Prepared 2026-12-10. All images are EXPERIMENTAL and not commercially cleared.", S), Spacer(1, 8)]
story += [Paragraph("What Wonder is", H2), Paragraph(
    "Wonder is an independent editorial publication that also makes desirable clothes (tagline: Business as usual; Conventional products, unconventional imagination). "
    "The goal is one complete original edition (premise, apparel designs, photography, a three-panel illustrated Chapter Barrier, film and sound, copy, an Instagram grid, schedule and economics) "
    "produced by an agentic creative system, reviewed by the owner before any physical products are made. Claude Code builds the system; the system's own agents originate and judge the creative work.", B)]
story += [Paragraph("What this experiment did", H2), Paragraph(
    "Four model families (Claude, Gemini, GPT, Kimi) each pitched three concepts from the owner's broad brief. Two critic models (Gemini 4 Neon, GPT-6.2) ranked the 12 pitches blind. "
    "The winning pitch's author then wrote a production prompt for each of nine disciplines. Five image models rendered each discipline from the same prompt, and the two critics ranked the anonymous results from the actual images. "
    "Architecture: plain Python, one spend-capped gateway to OpenRouter, role prompts, deterministic tools; no agent framework.", B)]
story += [Paragraph("Key findings (critics' view, not the owner's)", H2)]
for t in [
    "Summed critic ranks across disciplines: Nano Banana 3 (57), GPT Image 2.6 (53), FLUX 3.1 (45), Muse Image (44), Krea 2 Large (21). Both critics ranked Muse Image ($0.01 per image) first for raster illustration and editorial photography.",
    "Both critics ranked GPT Image first for impossible environments and Nano Banana 3 first for product visualization. Krea was last in most disciplines and was moderation-blocked on one photo.",
    "Reference-conditioned editing: one candidate redrew the supplied artwork and was disqualified; one critic said none passed an exact-artwork test. Preserving artwork likely needs deterministic compositing rather than regeneration.",
    "Chapter Barrier: some candidates put titles across the panel cut lines. A deterministic cut-line check is needed.",
    "The vector comparison is INVALID: a filename bug saved both Recraft outputs to one file (fixed in code), so critics saw one image twice. It must be rerun.",
    "The critics are two LLM families, each possibly biased toward its own family's images, and their agreement with the owner's taste is untested. The owner's reactions are the ground truth.",
]:
    story.append(Paragraph("- " + clean(t), B))
by = ed["costs"]["by_discipline"]
tot = ed["costs"]["total_usd"]
story += [Paragraph("Spend", H2), Paragraph(
    f"Total ${tot:.2f} of a $5.00 authorized cap. Roughly $0.90 was waste caused by engineering errors: about $0.52 on a first director round where reasoning models exhausted their token budget and a truncated reply was mis-parsed, "
    f"and about $0.38 on the invalid vector test. Fixes: reasoning effort is capped, truncated replies are treated as errors, and output filenames no longer collide. By discipline: "
    + ", ".join(f"{k.replace('_', ' ')} ${v:.2f}" for k, v in by.items()) + ".", B)]
story.append(PageBreak())

story += [Paragraph("Chosen concept and art direction", H1), Paragraph(clean(ed["premise"]), B), Spacer(1, 6), Paragraph(clean(ed["art_direction"]["text"]), B),
          Paragraph("Palette: " + ", ".join(ed["art_direction"].get("palette", [])), S)]
story.append(Paragraph("All 12 director pitches (blind ranking; author revealed)", H2))
for k, v in ed["pitches"].items():
    star = " [CHOSEN]" if ed.get("winner") == k else ""
    story.append(Paragraph(f"<b>{k}{star}</b> - {clean(short(v['model']))}: <b>{clean(v['concept']['title'])}</b>. {clean(v['concept']['premise'])}", B))
    story.append(Spacer(1, 3))
for cname, r in ed["pitch_critics"].items():
    if "error" not in r:
        story.append(Paragraph(f"<b>Critic {clean(short(cname))}</b> ranked {', '.join(r.get('ranking', []))}: {clean(r.get('prose', ''))}", C))
story.append(PageBreak())

for c in ed["categories"]:
    items = [Paragraph(c["name"].replace("_", " ").title(), H1), Paragraph(clean(c["definition"]), B),
             Paragraph("Prompt given to every model (written by the art director agent): " + clean(c["prompt"]), S)]
    story += items
    cands = [x for x in c["candidates"] if x.get("file")]
    if c["name"] == "vector_artwork":
        story.append(Paragraph("INVALID TEST: a filename bug saved both Recraft outputs to the same file, so only one image survives and the critics saw it twice. Rerun needed.", H2))
        cands = cands[:1]
    wide = c["name"] == "chapter_barrier"
    ncol = 1 if wide else 3
    cw = 6.9 * inch / ncol - 8
    cells = []
    if c.get("reference"):
        cells.append([pic(c["reference"], cw), Paragraph("reference artwork (must be preserved)", S)])
    for x in cands:
        cells.append([pic(x["file"], cw), Paragraph(f"<b>{clean(x['label'])}</b> {clean(short(x['model']))} ${x['cost']:.3f}", S)])
    for x in [x for x in c["candidates"] if not x.get("file")]:
        cells.append([Paragraph("FAILED", S), Paragraph(f"{clean(short(x['model']))}: {clean(x.get('error', '')[:90])}", S)])
    rows = [cells[i:i + ncol] for i in range(0, len(cells), ncol)]
    for row in rows:
        story.append(Table([[cell[0] for cell in row], [cell[1] for cell in row]], colWidths=[6.9 * inch / ncol] * len(row),
                           style=TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 1), (-1, 1), 8)])))
    lab = c.get("labels", {})
    for cname, r in c.get("critics", {}).items():
        if "error" in r:
            continue
        rk = " > ".join(f"{x} ({short(lab.get(x, '?'))})" for x in r.get("ranking", []))
        story.append(Paragraph(f"<b>Critic {clean(short(cname))}</b> ranks {clean(rk)}{' - SAYS NONE ARE GOOD ENOUGH' if r.get('none_good_enough') else ''}: {clean(r.get('summary', ''))}", C))
        story.append(Spacer(1, 3))
    story.append(PageBreak())

story += [Paragraph("Rights status of the models used (not legal advice)", H1)]
from importlib import import_module
import sys
sys.path.insert(0, str(ROOT))
models = import_module("wonder.models")
for m, spec in {**models.IMAGE, **models.VECTOR}.items():
    story.append(Paragraph(f"<b>{clean(m)}</b>: {clean(spec['rights'])}", B))
story.append(Spacer(1, 6))
story.append(Paragraph("No provider's terms address printing generated art on apparel, so commercial rights for that are inference everywhere. Nothing here is cleared for sale until the owner confirms. Full research: knowledge/research/model-terms.md.", B))

SimpleDocTemplate(str(OUT), pagesize=letter, leftMargin=0.8 * inch, rightMargin=0.8 * inch, topMargin=0.7 * inch, bottomMargin=0.7 * inch,
                  title="Wonder Stage 1 bake-off", author="Wonder").build(story)
print(OUT, round(OUT.stat().st_size / 1e6, 1), "MB")
