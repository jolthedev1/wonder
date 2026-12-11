import re, sys
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, PageBreak, KeepTogether
from PIL import Image as PI
R = Path(__file__).resolve().parent.parent
B = ParagraphStyle("b", fontName="Helvetica", fontSize=9.5, leading=13.5, spaceAfter=5)
H1 = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=20, leading=24, spaceAfter=6)
H2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=12.5, leading=16, spaceBefore=10, spaceAfter=4, textColor=colors.HexColor("#1C2B22"))
BL = ParagraphStyle("bl", parent=B, leftIndent=12, bulletIndent=2)
SM = ParagraphStyle("sm", parent=B, fontSize=8, leading=10.5, textColor=colors.HexColor("#555555"))
Q = ParagraphStyle("q", parent=B, leftIndent=10, borderPadding=4, textColor=colors.HexColor("#1C2B22"), fontName="Helvetica-Oblique")
def p(t, s=B): return Paragraph(re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t.replace("&", "&amp;")), s)
def bl(t): return Paragraph(re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t.replace("&", "&amp;")), BL, bulletText="•")
def img(path, w=174*mm):
    im = PI.open(R / path); h = w * im.height / im.width; return Image(str(R / path), width=w, height=h)
S = []
S += [p("Wonder: status and creative direction brief", H1), p("Written for sharing with another AI collaborator. Project: Wonder, an AI-run independent editorial publication that also makes clothes. Date: 2026-12-11.", SM)]
S += [p("1. What Wonder is and the rules it runs under", H2),
 p("Wonder's line is <i>Business as usual. Conventional products. Unconventional imagination.</i> It is an editorial publication (stills, short films, sound, copy) plus an apparel collection per edition. The owner wants extraordinary imagination presented with complete seriousness: charming, entertaining, broadly appealing, sophisticated but not pretentious. Never quiet conceptual art."),
 bl("**Division of labour:** Claude Code builds the platform (Python, plain-code orchestration, hosted model calls, deterministic tools). Wonder's own agents (ideator, world builder, art director, critics, house stylist, publication director) originate and judge ALL creative work. The engineer never writes production creative content, prompts individual assets or rescues weak output; weak output means improving the reusable capability."),
 bl("**Four pillars on one edition manifest:** autonomous creative production; Wonder HQ review pack; autonomous publication (dry-run only); Shopify-native commerce with Apliiq print-on-demand."),
 bl("**Hard limits:** $15 validation inference cap (about $4.46 spent so far). No deployment, supplier contact, account creation, orders or publication are authorised. Wordmark, edition numbers, titles and product lettering are applied by code, never by image models. Unknown supplier facts are marked 'needs confirmation'.")]
S += [p("2. The owner's feedback on round 1", H2),
 p("The first mood sheets for a validation edition looked weak. The owner said they did not look that good, and asked for an evaluation of what was going wrong, different image-generation approaches, a stronger aesthetic, and continuity of the overall Wonder look."),
 p("After round 2 the owner said it is better but does not quite feel premium. The owner prefers the penguin and polar-bear reference images, and wants to push creation further with randomisation within bounds, so that on a profile grid the work reads like a mosaic of different art styles and subjects that still hangs together.", Q)]
S += [p("3. The owner's reference, for orientation", H2), img("knowledge/references/brief_p7_10.jpg", 110*mm),
 p("Owner-approved reference: a profile grid where every edition is a different surprising subject (penguins playing golf, an astronaut mowing a lunar lawn, a polar bear on holiday), each with the same three-part structure: a hero photo, a second photo, and a cap with a small embroidered emblem and italic lettering. Constant frame, wordmark and ivory ground.", SM),
 img("knowledge/references/brief_p7_8.jpg", 110*mm),
 p("The same references as framed 'Wonder cards'.", SM)]
S += [PageBreak(), p("4. What was diagnosed after round 1 (by Wonder's own house-stylist agent)", H2),
 bl("The mood frames were bare generations in a grid; there was no shared presentation like the ivory card in the references."),
 bl("The premise was not visible in most frames: generic atmosphere instead of the extraordinary situation."),
 bl("Gloomy light and cluttered frames; several had no single clear subject."),
 bl("Illustrations were small and timid, closer to a muted almanac than a bold poster."),
 bl("The owner's reference images were shown to text agents only; the image models never saw them."),
 p("Full text: knowledge/research/aesthetic-gap-edition-001.md in the repository.", SM)]
S += [p("5. What was built in response (round 2)", H2),
 bl("**House look:** the house-stylist agent wrote a permanent, agent-authored house look from the references (ivory paper, clean daylight, one-second comprehension, a single clear subject, anti-AI finish). It is injected into every agent's context. Each edition still chooses its own subject, palette and typography."),
 bl("**Wonder card:** the ivory card, italic caption line and wordmark are applied by code to every editorial image; the art director and critics judge framed work."),
 bl("**Reference conditioning:** approved style references now condition image generation, with an instruction not to copy their subjects."),
 bl("**Hero tournament:** pieces the art director flags as high potential are drafted by two model families and judged pairwise by a critic of a different family."),
 bl("**Plan fields:** each still carries 'what a stranger sees in one second' and a subject-scale field."),
 bl("**Gate-1 fix:** a 'revise' verdict is answered once by the world builder and re-judged instead of being dropped."),
 bl("**Release programming:** a publication director agent plans a multi-week release (posts, carousels, reels, a three-panel Chapter Barrier) with a cross-family critic; code validates it.")]
S += [PageBreak(), p("6. Round 2 proposals (premises reused from round 1)", H2),
 p("**P003 The Daily Loaf.** The town bakery bakes one loaf the size of its shop. Art direction 'Colour Supplement, Hard Sun': 1960s colour-supplement reportage."),
 img("editions/edition-002/assets/mood_P003.jpg", 160*mm),
 p("**P005 The Club Sleeper.** Passengers ride a sleeper through a model railway while giant club members tend the line. Art direction 'The Night Mail Poster': tungsten-lit photography with flat lithograph illustration."),
 img("editions/edition-002/assets/mood_P005.jpg", 160*mm),
 p("**P006 The Ocean Limited.** A luxury sleeper crosses open turquoise ocean on submerged rails. Art direction 'Kodachrome Timetable': the railway's own 1955 publicity."),
 img("editions/edition-002/assets/mood_P006.jpg", 160*mm),
 p("Round 2 cost $2.41. The validation stage has used about $4.46 of $15. No proposal has been picked and no production has started.", SM)]
S += [p("7. Engineering read of why it still does not feel premium", H2),
 p("This is a diagnosis of the pipeline's structure, not a creative judgment on any piece. Comparing the proposal sheets with the owner's reference grid:"),
 bl("**The unit of variety is wrong.** In the reference, variety lives across editions: each edition is a different subject, place and palette, and the grid reads as a mosaic. Our proposal sheets explode ONE world into twelve frames, so the sheet is internally uniform and not surprising, and nothing shows what the profile grid would look like across editions."),
 bl("**The gag is not instantly legible.** The reference subjects are an animal or figure doing a recognisable human leisure activity in an incongruous place: subject + activity + setting. Ours tend to be atmospheric worlds with human subjects; the extraordinary situation is often implied, not shown."),
 bl("**Clarity and finish.** The reference frames are bright, saturated, high-key daylight with one large subject and a plain background. Premium here comes from restraint and clarity, not mood."),
 bl("**The product echoes the hero.** The cap carries the same motif as a small embroidered emblem plus an italic line. Our apparel was planned separately and only after the editorial world."),
 bl("**Constant structure.** Every edition has the same hero / second image / product triplet and a constant frame, so the diversity reads as intentional.")]
S += [p("8. Direction agreed for the next round: bounded randomisation and a mosaic review", H2),
 p("Instead of one world explored twelve ways, the next proposal stage generates a SEASON MOSAIC: several short edition seeds drawn from a bounded random lottery, each previewed as a triplet (hero, second image, cap tile) and shown together as a profile grid, as in the owner's reference."),
 bl("**Lottery within bounds (code):** draws a subject class, a human activity, an incongruous setting, a palette family and a rendering approach from curated vocabularies. Bounds stay constant: one clear subject, deadpan seriousness, bright natural light, instantly legible in one second, embroiderable as a small emblem, broadly appealing."),
 bl("**Agents keep creative control:** the ideator receives draws as provocations it may bend or reject (with a recorded reason); the art director chooses medium, palette and style per edition."),
 bl("**Mosaic review (code + agents):** a deterministic profile-grid composite with edition headers shows the whole season; a cross-family critic judges the mosaic as a whole (variety without chaos, premium feel, continuity) and each edition's triplet; it may reject all."),
 bl("**Owner selects 1-3 editions** from the mosaic before any full production. Cost target for the mosaic round: roughly $1.5-2.5."),
 p("Open questions for a collaborating AI: which constraints best separate 'charming and premium' from 'novelty merch'; how to bound randomness so ideas stay fresh but the grid stays coherent; how a critic should compare two grids.", SM)]
out = R / "share" / "wonder-status-and-direction.pdf"
SimpleDocTemplate(str(out), pagesize=A4, leftMargin=18*mm, rightMargin=18*mm, topMargin=16*mm, bottomMargin=16*mm, title="Wonder: status and creative direction brief").build(S)
print(out)
