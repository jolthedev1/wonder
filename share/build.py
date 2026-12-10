import json
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak, KeepTogether
from PIL import Image as PI
INK=colors.HexColor("#1e2c22"); MUTE=colors.HexColor("#6f6a5c")
ss=getSampleStyleSheet()
H1=ParagraphStyle("h1",fontName="Times-BoldItalic",fontSize=26,leading=30,textColor=INK,spaceAfter=6)
H2=ParagraphStyle("h2",fontName="Times-BoldItalic",fontSize=17,leading=21,textColor=INK,spaceBefore=12,spaceAfter=4)
H3=ParagraphStyle("h3",fontName="Helvetica-Bold",fontSize=10,leading=13,textColor=INK,spaceBefore=6,spaceAfter=2)
B=ParagraphStyle("b",fontName="Times-Roman",fontSize=10.5,leading=14.2,spaceAfter=5)
S=ParagraphStyle("s",fontName="Helvetica",fontSize=8.5,leading=11,textColor=MUTE,spaceAfter=6)
L=ParagraphStyle("l",parent=B,leftIndent=12,bulletIndent=2,spaceAfter=2)
W=A4[0]-36*mm
def img(path,width=W):
    w,h=PI.open(path).size; return Image(path,width=width,height=width*h/w)
def bl(items): return [Paragraph(i,L,bulletText="•") for i in items]
def tbl(rows,cw):
    t=Table([[Paragraph(str(c),ParagraphStyle("c",fontName="Helvetica-Bold" if i==0 else "Helvetica",fontSize=8,leading=10)) for c in r] for i,r in enumerate(rows)],colWidths=cw,repeatRows=1)
    t.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP"),("LINEBELOW",(0,0),(-1,-1),.25,colors.HexColor("#cdbf9f")),("BACKGROUND",(0,0),(-1,0),colors.HexColor("#f3ead8"))])); return t
d=json.load(open("editions/stage3-worlds/edition.json"))
st=[]
st+=[Paragraph("Wonder. Platform and agent progress report",H1),Paragraph("Written for a reader with no prior context. Date: 10 December 2026. Local-only system; no deployment, supplier contact, account creation or publication has occurred.",S)]
st+=[Paragraph("1. What Wonder is",H2),Paragraph("Wonder is an independent editorial publication that also makes clothes (\"Business as usual. Conventional products. Unconventional imagination.\"). The unit of creativity is the <b>edition</b>: an editorial world of 8 to 16 varied pieces (photography, film, illustration), with a Chapter Barrier (a 3-panel vintage-poster image that slices across three Instagram grid tiles), four apparel categories, and a publication schedule. The owner reviews and approves; Wonder's agents originate and judge the creative work. The engineer (Claude Code) builds the machinery only: role instructions, deterministic tools, tests. It does not write production creative content or rescue weak outputs.",B)]
st+=[Paragraph("Four pillars, one shared manifest (<font name=Courier>editions/&lt;id&gt;/edition.json</font>): (1) autonomous creative production, (2) Wonder HQ owner platform, (3) autonomous publication engine (official Meta API, later), (4) Shopify-native commerce (Horizon theme). Hosted inference only (OpenRouter, Together); everything runs locally; every model call goes through one spend-capped, logged gateway.",B)]
st+=[Paragraph("2. What happened and what we learned",H2)]
st+=bl(["<b>Stage 1</b> ($3.33): a model bake-off. Strong images, but weak editorial concepts and homogeneous apparel. Wordmark and lettering are now made by code, never by image models.",
 "<b>Stage 2</b> ($1.32): six miniature edition pitches. The owner rejected all six as contrived, visually confusing, or too thin as worlds; the apparel was a formula (small-icon caps, then back prints). Twelve critic reviews produced zero rejections: critics were lenient and primed by the premise text. Recorded as taste evidence, not regenerated.",
 "<b>Diagnosis:</b> we were optimising one hero image and a clever sentence; a language model asked for unusual ideas from a brand prompt converges on stock surrealism; critics saw the premise and over-trusted text; the apparel brief was per-batch, not per-collection."])
st+=[Paragraph("3. Revised creative method (built this session)",H2),Paragraph("Research by three subagents (tagged as from-memory / search-snippet / read-in-full; effect sizes need checking before external quotation) fed a modular crew. Each step is one role (a prompt file) plus free deterministic gates:",B)]
st+=[tbl([["Step","Role","Free code gate","Output"],
["0 Seed draw","code","distinct domains, at least 2 non-comic registers, anchors not reused","(anchor, transformation, register, voice) tuples"],
["1 Premises","director on 3 model families","-","premises: stranger sentence, the image, one transformation, what emerges"],
["2 Triage","editor (different family, text only; never sees rationale)","may select none","at most 3 premises"],
["3 Research","researcher + Wikipedia fetch","URL and licence recorded","vocabulary pack"],
["4 World bible","world builder","shot-grid cells assigned by code so beats vary","bible + 12 beats + thinness verdict"],
["5 Visuals / apparel","art director, apparel director","image checks (blur, duplicates, flat); capsule diversity check","images, apparel directions"],
["6 Blind read","vision model sees ONLY the image; grader compares to premise","only 'none' is cut; 'partial' is shown with a flag","comprehension verdict"],
["7 Critic","different family, premise-free, at most 3 images","may reject all; no forced quota","show / cut"],
["Owner gate","HQ approve / reject / request change","decisions saved against the exact manifest version","decisions.jsonl"]],[24*mm,42*mm,52*mm,W-118*mm])]
st+=[Spacer(1,4),Paragraph("Key design choices: diversity is built into the inputs (seed sampling) rather than temperature; the producer and judge are always different model families; no numeric creativity scores; novelty informs but never auto-rejects; a closed-vocabulary matrix checks that an apparel capsule varies garment, silhouette, fabric, colour, graphic lane, scale, placement, decoration and role.",B)]
st+=[PageBreak(),Paragraph("4. Stage 3 results: three editorial worlds (owner-authorised cap $0.90; spent $0.805)",H2),
 Paragraph("From 45 premises (3 model families, 9 code-drawn seeds) the editor shortlisted three. Below: hero, two range scenes and the Chapter Barrier thumbnail per world (cheap Muse image model, exploration quality, no lettering). Rows: Top Floor, The Small Captains, The Ice Road Caravan.",B),img("share/s3sheet.jpg")]
for w in d["worlds"]:
    blk=[Paragraph(f"{w['name']}",H2),Paragraph(w["premise"],B),Paragraph("Storyboard (12 pieces, one per code-assigned cell of scale, subject and mood):",H3)]
    blk+=bl([b[:150]+("..." if len(b)>150 else "") for b in w["beats"][:6]]); blk.append(Paragraph("(six more beats in the full pack)",S))
    blk+=[Paragraph("Apparel directions (garment-first, not souvenirs):",H3)]+bl([a.get("idea","") for a in w["apparel"]])
    blk+=[Paragraph("Chapter Barrier direction:",H3),Paragraph(w["barrier"],B),Paragraph("Editor's honest thinness note: "+w["thin"][:320],S)]
    st+=[PageBreak()]+blk
st+=[PageBreak(),Paragraph("5. Honest assessment of Stage 3",H2)]
st+=bl(["The three worlds are recognisable and varied in setting, with visibly different image treatments (photographic scenes plus a lithographic Barrier). The blind readers understood Top Floor and the Ice Road Caravan. The Small Captains was only partly understood (a teddy in a lifejacket in a boat; the idea of boats built for toys did not come through).",
 "<b>The independent taste critic did not run.</b> Its worst-case cost estimate ($0.20) exceeded the $0.095 left under the cap and the spend guard correctly refused. Judgment so far is the editor's (text) and blind readers' only.",
 "<b>Apparel homogenisation persists across worlds.</b> All three worlds were given a cream felt \"W\" appliqué crewneck and a similar cap, cap, back-print tee, crewneck, hoodie structure. The diversity check works within one world's set but nothing yet checks across worlds or editions. No apparel mockups exist yet, so desirability is untested visually.",
 "<b>The premise pool clustered</b> into about nine templates because each seed was reused five times by a model. Fix: one premise per seed per family.",
 "These are explorations, not produced editions, and the images are experimental output, not commercially cleared artwork."])
st+=[Paragraph("6. Platform built (all local)",H2)]
st+=bl(["<b>Review Pack</b>: from one manifest, auto-generates an interactive HTML view, a PDF, an edition ZIP and per-product manufacturing ZIPs with a sha256 file manifest. Supports normal editions, pitches and editorial worlds. Hardened against path traversal and malformed manifests.",
 "<b>Wonder HQ</b>: home page listing each edition with one next action; approve / reject / request-change bars inside the Review Pack; a field to paste a Shopify product URL or ID per product; decisions are append-only and tied to the manifest hash so edits mark earlier approvals stale; refinement requests are queued (no agent consumes them yet).",
 "<b>Storefront and Shopify</b>: a static local storefront preview and dry Admin-GraphQL payloads generated from the same manifest. Rules: never <font name=Courier>productSet</font>; only update products the owner has linked (Apliiq owns variants and fulfilment); Wonder writes only its own metafield namespace; unverified supplier facts are omitted, never invented.",
 "<b>Publication engine</b>: dry-run Instagram publisher; ordered schedule requiring approval and due time; halts on any failure; idempotent state file; PAUSE file stops it. Not connected to any account.",
 "<b>Deterministic finishing</b>: wordmark, edition numbers and titles composed by code (VTracer-traced provisional wordmark; Playfair Display Italic with Libre Baskerville); Chapter Barrier slicing with cut-line safety; 3:4 grid; 300 dpi artwork export with transparency checks; mockup compositing that preserves artwork pixels.",
 "<b>Spend control</b>: stage caps in <font name=Courier>authorized.json</font>, in-flight accounting, failed-call logging, key redaction. Lifetime spend about $5.45 across Stages 1 to 3. 27 automated tests pass."])
st+=[Spacer(1,4),Paragraph("Screens (local):",H3),Table([[img("share/hq.jpg",W/2-6),img("share/storefront.jpg",W/2-6)]],colWidths=[W/2,W/2]),Paragraph("Left: Wonder HQ home card showing the next action. Right: local storefront preview built from the manifest (fixture edition, labelled as a fixture). The Review Pack PDF first page is below.",S),img("share/pack_page.png",W*0.55)]
st+=[PageBreak(),Paragraph("7. Known gaps and open items",H2)]
st+=bl(["Review Pack PDF titles use a default serif, not Playfair; films with synchronised sound are not yet supported in the pack; only page 1 of the PDF has been visually checked.",
 "Critic calibration against the owner's approved and rejected examples (about $0.3) is unrun and needs authorization.",
 "Apliiq: REST API researched (HMAC auth, catalogue, artwork upload, orders); decorated pricing and whether API designs create Shopify products are unverified; the owner creates and links products manually for now.",
 "Instagram: no native scheduling and no idempotency key in the official API; grid tiles are 3:4 while API image ratios are 4:5 to 1.91:1, so the Barrier's right panel is published first; 3:4 acceptance is unverified.",
 "Licences: FLUX.2 dev/klein, Higgs Audio, OpenTryOn are non-commercial; Remotion needs a paid company licence; adopt list: VTracer, resvg, FontTools, FFmpeg, PySceneDetect, Playwright, Marqo-FashionSigLIP, Met Open Access (CC0)."])
st+=[Paragraph("8. Decisions waiting on the owner",H2)]
st+=bl(["Which of the three worlds, if any, to develop further (a new cap is needed for the critic pass and apparel mockups).","Approve or redirect the provisional traced wordmark.","Confirm Playfair Display Italic and Libre Baskerville as title and body faces.","Later owner actions: Apliiq account and API key, Shopify Dev Dashboard app, Instagram professional account."])
SimpleDocTemplate("share/wonder-progress-report.pdf",pagesize=A4,leftMargin=18*mm,rightMargin=18*mm,topMargin=16*mm,bottomMargin=16*mm,title="Wonder platform and agent progress report").build(st)
