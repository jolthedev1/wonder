"""Editorial world development: research pack -> world bible (premise, logic, tone, inhabitants, places, objects, rituals, 8-16 piece opportunities, apparel opportunities, Barrier idea)
-> art-direction identities (several DISTINCT interpretations of one premise) -> the production plan the art director writes (pieces, apparel, films) with variety SUGGESTIONS from code."""
import json
from . import crew, garments, research, variety
from .tools import recipes, typeset

PLAN_SCHEMA = ('{"identity": {"name":..., "emotional_register":..., "palette":[hex...], "type_pairing":..., "typography": {"display": "font slug", "text": "font slug", "why": "..."}, "motifs":[...], "photographic_vocabulary":..., "illustration_vocabulary":..., "constraints":[...]}, '
               '"point_of_view": "one paragraph: what it feels like to be inside this edition; the three images a reader will remember", '
               '"stills": [{"id":"s01", "department": "photography|illustration|graphic|typographic", "slot": "what this piece is in the edition", "assignment": "the moment/subject", "potential": "high|normal|low", "purpose": "its editorial job in a word or two (e.g. reveal, deepen, surprise, contrast, delight, connect, sell, or your own)", "if_removed": "what the edition would lose without this piece; if nothing, do not plan it", "presentation": {"mode": "full_bleed|thin_border|framed|typographic", "signature": "none|small", "paper": "#hex if bordered/framed/typographic", "text": "typographic only: the words (set by code)"}, '
               '"one_second": "what a stranger would say this picture shows, in one sentence, with no caption (the premise must be visible, not implied)", "brief": {"prompt":..., "medium":..., "tradition":..., "period": "optional historical period of the treatment", "composition": "viewpoint, scale and arrangement", "texture": "surface and material finish", "aspect":"4:5", "owner_refs": false, "subject_scale": "how large the subject is and why", "recipe":"none or a finishing recipe", "recipe_strength":1.0, "recipe_params":{}, "continuity":["bible ids of recurring cast/places/objects shown"], "ref_terms":[...], "use_refs":false, "constraints":[...]}}], '
               '"barrier": {"prompt":..., "medium":..., "title":..., "edition_label":...}, '
               '"bible": [{"id":"b1", "subject_kind":"character|place|object", "name":..., "prompt": "what this recurring subject is, concretely", "medium":"editorial fashion photograph"}], '
               '"films": [{"id":"f1", "still": "s01", "seconds": 4, "technique": "ken_burns|i2v_draft_480p", "motion_prompt":..., "sound": {"bed": {"kind": "room|wind|rain", "gain": 0.4}, "hits": [{"t": 1.0, "what": "tap|thunk|whoosh|chime|footstep", "gain": 0.7}], '
               '"generated": {"music": {"prompt": "optional generated music brief"}, "foley": [{"t": 1.0, "prompt": "specific sound"}]}}}]}')

APPAREL_SCHEMA = ('[{"id":"a1", "name":..., "garment":"tee|hoodie|crewneck|cap", "blank":"EXACT blank name or style code from the CATALOGUE list", "colour":"#hex (rendering)", "colour_name":"an exact colour name offered on that blank", "placement":"...", "technique":"a decoration service the blank offers (embroidery|dtg|patch|label)", '
                  '"print_width_in": 8, "retail_usd": 48, "flat_art": false, "content":"image|type-led|insignia|no image", "plate_prompt": "art plate on a flat plain background, no lettering (omit for type-led)", '
                  '"type_specs":[{"w_in":8,"h_in":8,"colors":["#hex"],"items":["see typeset: text/rule/circle/star/rect items; font = a slug from the FONT MENU"]}], "onbody": {"scene": "who wears it, where, light"}, '
                  '"rationale": "why a person would want to WEAR this", "variants":[{"colour":..., "placement":..., "scale":1.0}]}]')


def research_pack(premise, edition):
    anchor = (premise.get("_tuple") or {}).get("anchor", premise["stranger"])
    try: srcs = research.wikipedia_extract(anchor)
    except Exception: srcs = []
    r = crew.call("researcher", f"Territory: {anchor}. Premise: {premise['stranger']}. Public extracts follow (with URLs). Compress into a vocabulary pack of real specifics (terms, roles, objects, rituals, places, textures, visual traditions, true surprises); "
                  "mark anything unsupported as 'unsure'. Return JSON {\"territory\":..., \"specifics\": {\"terms\":[],\"roles\":[],\"objects\":[],\"rituals\":[],\"places\":[],\"visual_traditions\":[],\"details\":[]}}\n\n" + json.dumps(srcs)[:5000], edition=edition)
    r["sources"] = [{"url": s.get("url"), "licence": s.get("licence")} for s in srcs]; return r


def bible(premise, pack, edition, revise_note=None, previous=None):
    rv = (f"\nTHE EXECUTIVE CREATIVE DIRECTOR ASKED FOR A REVISION of your previous bible. Address exactly this, keep what already worked, and make the storyboard carry the premise (the transformation visible in most pieces):\n{revise_note}\nPREVIOUS BIBLE: {json.dumps(previous)[:5000]}\n") if revise_note else ""
    return crew.call("world_builder", rv + f"Build this world.\nPremise: {premise['stranger']}\nThe single image: {premise.get('image')}\nThe transformation: {premise.get('transformation')}\nVocabulary pack: {json.dumps(pack.get('specifics'))[:4000]}\n\n"
                     "Plan 8-16 editorial pieces, each a specific moment (not a category), varied in subject, scale, mood and medium opportunity; not every piece shows the transformation. Include an honest thinness verdict. "
                     "Return JSON {\"bible\": {\"name\":..., \"premise\":..., \"familiar\":..., \"extraordinary\":..., \"cast\":[], \"places\":[], \"rituals\":[], \"objects\":[], \"sounds\":[], \"palette_and_light\":..., \"tone\":..., \"commercial_identity\":...}, "
                     "\"beats\": [one line each], \"thin\": \"is this rich enough for 8-16 varied pieces? what repeats?\", \"apparel_hints\": [4-6 garment ideas], \"barrier\": \"a poster idea\"}", edition=edition)


def identities(world, edition, n=3):
    """Several genuinely different artistic interpretations of the SAME premise (different photographic traditions, illustration vocabulary, palette, type, motion language)."""
    r = crew.call("art_director2", f"Write {n} DISTINCT art-direction identities for this world: they must differ in photographic tradition, illustration vocabulary, palette logic, type, and motion language, not just adjectives. "
                  "Each: a name, the artistic argument (why this serves the world), key traditions, palette hexes, what would make it exceptional, what it risks. Return JSON {\"approach\": [{\"name\":..., \"argument\":..., \"traditions\":[], \"palette\":[], \"frame_prompts\": [4 image prompts for cheap mood frames, varied scale]}]}\n\n" + json.dumps(world)[:5000], edition=edition)
    ap = r["approach"] if isinstance(r["approach"], list) else [r["approach"]]
    return ap[:n]


def _influences(k=14, seed=0):
    try: return variety.influences(k, seed=seed)
    except Exception: return []


PIECE_SCHEMA = ('{"id":"p1", "department": "photography|illustration|graphic|typographic", "assignment": "the moment/subject", "purpose": "its editorial job", "if_removed": "what would be lost without it", "potential": "high|normal", '
                '"presentation": {"mode": "full_bleed|thin_border|framed|typographic", "signature": "none|small", "paper": "#hex", "caption": "framed only", "text": "typographic only", "font": "font slug"}, '
                '"brief": {"prompt": "...", "medium": "...", "tradition": "...", "period": "...", "composition": "...", "texture": "...", "aspect": "4:5", "owner_refs": false, "recipe": "none or a finishing recipe"}}')


def _art_draws(world, k=4):
    try:
        from . import mosaic; return mosaic.art_draws(k, seed=len(json.dumps(world)))
    except Exception: return []


def preview(world, edition, note=None, previous=None):
    """An ECONOMICAL exploratory preview of an edition for the profile mosaic: the art director chooses an identity and the 3-6 pieces that best show what this edition would be.
    Not a fixed structure (no triplet, no mandatory product or frame). A redirect note from the curator rewrites it once."""
    rv = (f"\nTHE CURATOR REDIRECTED THIS EDITION'S ART DIRECTION. Their note: {note}\nYour previous preview: {json.dumps(previous)[:3000]}\nMake a genuinely different direction, not a variation.\n") if note else ""
    r = crew.call("art_director2", rv + "Write an EXPLORATORY PREVIEW of this edition for Wonder's profile: an art-direction identity and the 3 to 6 pieces that would best show a stranger what this edition will be "
                  "(any mix of photography, illustration, printmaking, painting, three-dimensional, textile, graphic or typographic posts, or a product concept, whatever this world deserves; no fixed structure). "
                  "Each piece must earn its place: give its editorial purpose and what would be lost without it. Choose each piece's tradition, period, composition, texture and presentation deliberately; "
                  "make them different artistic experiences of one recognisable world. The small Wonder. signature is optional and quieter is better; borders thin where used; full bleed welcome. "
                  f"ARTISTIC PROVOCATIONS drawn at random by code (consider, combine, bend or ignore): {json.dumps(_art_draws(world))}. "
                  f"INFLUENCES you may cite or ignore: {json.dumps(_influences(8, len(json.dumps(world))))}. FINISHING RECIPES available: {', '.join(recipes.RECIPES)}. FONT MENU: {json.dumps(_font_menu())[:1500]}. "
                  "Return JSON {\"approach\": {\"identity\": {\"name\":..., \"argument\": \"why this direction serves the world\", \"emotional_register\":..., \"traditions\":[...], \"palette\":[hex...], \"typography\": {\"display\": \"font slug\", \"text\": \"font slug\"}, \"motifs\":[...], \"risks\":...}, "
                  f"\"pieces\": [{PIECE_SCHEMA}]}}}}\n\nWORLD: {json.dumps(world)[:4500]}", edition=edition)
    ap = r["approach"]; ap.setdefault("pieces", []); ap["pieces"] = [p for p in ap["pieces"] if isinstance(p, dict) and (p.get("brief", {}).get("prompt") or (p.get("presentation") or {}).get("text"))][:6]
    return ap


def plan(world, identity, edition, n_stills=10, note=None):
    """The art director writes the editorial production plan (stills, Barrier, bible, films) INSIDE the chosen identity. Apparel is planned separately (plan_apparel) AFTER the real Apliiq catalogue is available.
    Code supplies variety suggestions, challenges and influences; the art director may ignore all of them."""
    sugg = [s["suggestion"] for s in variety.suggest(n_stills, seed=len(json.dumps(world)))]
    r = crew.call("art_director2", f"Write the editorial production plan for this edition inside the chosen identity. About {n_stills} pieces (anywhere from 8 to 16: FEWER STRONG PIECES BEAT A FULL SHOT LIST) across photography, illustration, graphic and typographic posts; "
                  f"vary tradition, medium, scale, viewpoint, mood, period, texture and colour so each piece is a different artistic experience of one world. EVERY PIECE MUST EARN ITS PLACE: give each an editorial purpose and say what would be lost without it; "
                  f"no generic coverage (an interchangeable detail, portrait, object or interior is filler unless it reveals a ritual, character, story, texture or contrast specific to this world). An ordinary subject belongs when its treatment and contribution are exceptional. "
                  f"Choose each piece's presentation (full bleed, thin border, framed with a short caption, or a typographic post set by code); the small Wonder. signature is optional per piece and quieter is better. "
                  f"Set owner_refs true only where conditioning on the owner's reference images would genuinely help that piece (it pulls toward their photographic finish). "
                  f"Plus one Chapter Barrier (the edition's signature three-panel format), two short films with sound plans (apparel comes later, do not plan it now). "
                  f"Variety SUGGESTIONS from code (optional provocations; overrule freely): {json.dumps(sugg)}. INFLUENCES you may cite or ignore (real practitioners and traditions; never copy, translate their method into this world): {json.dumps(_influences(14, len(json.dumps(world))))}. "
                  f"FINISHING RECIPES (tools you may specify per piece, or none; recipe_params e.g. {{\"inks\": [hex...]}} for ink_set/linocut): {', '.join(recipes.RECIPES)}. Models do not honour print media (woodcut, linocut, engraving, risograph): choose those recipes to make the medium true. "
                  f"Recurring cast, places or objects need a 'bible' entry and 'continuity' ids on every still that shows them. Choose edition typography from the FONT MENU (it is not limited to the house type): {json.dumps(_font_menu())}. "
                  f"ARTISTIC PROVOCATIONS drawn at random by code (optional): {json.dumps(_art_draws(world, 5))}. "
                  + (f"THE CURATOR ASKED FOR THE PLAN TO BE REWRITTEN: {note}\n" if note else "")
                  + f"Return JSON {{\"approach\": {PLAN_SCHEMA}}}\n\nWORLD: {json.dumps(world)[:4500]}\nIDENTITY: {json.dumps(identity)[:2500]}", edition=edition)
    return r["approach"]


def _font_menu():
    try: return typeset.menu()
    except Exception: return []


def plan_apparel(world, identity, plan_so_far, edition, n=4):
    """Garment-first apparel plan written against the REAL catalogue (blanks, colours, decoration services) and the editorial work already made, so designers never design what the supplier cannot manufacture."""
    cat = garments.menu(["tee", "hoodie", "crewneck", "cap", "beanie", "bucket"], 70)
    r = crew.call("art_director2", f"Write {n} apparel products for this edition (more or fewer if the range warrants), designed GARMENT-FIRST: people must want to wear them; type-led, insignia, small-placement and no-image garments are welcome; not souvenirs, not the poster on a shirt. "
                  f"Choose each blank EXACTLY from the CATALOGUE (name or style code), a colour name that blank really offers, and a decoration service it lists; respect the supplier limits you are given. For each: name the real garment a stylist would pair it with and the real brand rail it would sit beside; "
                  f"if it would be the weakest item there, redesign it. For type-led and insignia, write type_specs with fonts from the FONT MENU (edition typography is not limited to the house type); mockups are flat-lays, on-body only for the hero. "
                  f"SUPPLIER LIMITS: embroidery about 4 x 4 in (hats and beanies about 4 x 2 in), text height at least 1/4 in (1/2 in recommended), at most 5 embroidery colours; DTG up to 13.5 x 15.5 in, 150 dpi minimum; screen print cannot be dropshipped (do not use). "
                  f"INFLUENCES (fashion, optional): {json.dumps(variety.influences(8, seed=3, disciplines=['fashion', 'typography', 'graphic']) if hasattr(variety, 'influences') else [])}. FONT MENU: {json.dumps(_font_menu())}. "
                  f"CATALOGUE:\n" + "\n".join(cat) + f"\nReturn JSON {{\"approach\": {{\"apparel\": {APPAREL_SCHEMA}}}}}\n\nWORLD: {json.dumps(world)[:3000]}\nIDENTITY: {json.dumps(identity)[:2000]}\nEDITORIAL PLAN SO FAR: {json.dumps({'point_of_view': plan_so_far.get('point_of_view'), 'stills': [s.get('assignment') for s in plan_so_far.get('stills', [])]})[:2500]}", edition=edition)
    ap = r["approach"]; return ap["apparel"] if isinstance(ap, dict) else ap
