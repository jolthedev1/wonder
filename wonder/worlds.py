"""Editorial world development: research pack -> world bible (premise, logic, tone, inhabitants, places, objects, rituals, 8-16 piece opportunities, apparel opportunities, Barrier idea)
-> art-direction identities (several DISTINCT interpretations of one premise) -> the production plan the art director writes (pieces, apparel, films) with variety SUGGESTIONS from code."""
import json
from . import crew, garments, research, variety
from .tools import recipes, typeset

PLAN_SCHEMA = ('{"identity": {"name":..., "emotional_register":..., "palette":[hex...], "type_pairing":..., "typography": {"display": "font slug", "text": "font slug", "why": "..."}, "motifs":[...], "photographic_vocabulary":..., "illustration_vocabulary":..., "constraints":[...]}, '
               '"point_of_view": "one paragraph: what it feels like to be inside this edition; the three images a reader will remember", '
               '"stills": [{"id":"s01", "department": "photography|illustration|graphic", "slot": "what this piece is in the edition", "assignment": "the moment/subject", "potential": "high|normal|low", '
               '"one_second": "what a stranger would say this picture shows, in one sentence, with no caption (the premise must be visible, not implied)", "brief": {"prompt":..., "medium":..., "tradition":..., "aspect":"4:5", "subject_scale": "the one main subject fills roughly 30-60% of the frame", "recipe":"none or a finishing recipe", "recipe_strength":1.0, "recipe_params":{}, "continuity":["bible ids of recurring cast/places/objects shown"], "ref_terms":[...], "use_refs":false, "constraints":[...]}}], '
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


def plan(world, identity, edition, n_stills=10):
    """The art director writes the editorial production plan (stills, Barrier, bible, films) INSIDE the chosen identity. Apparel is planned separately (plan_apparel) AFTER the real Apliiq catalogue is available.
    Code supplies variety suggestions, challenges and influences; the art director may ignore all of them."""
    sugg = [s["suggestion"] for s in variety.suggest(n_stills, seed=len(json.dumps(world)))]
    r = crew.call("art_director2", f"Write the editorial production plan for this edition inside the chosen identity. {n_stills} stills across photography/illustration/graphic (varied medium, scale, mood: one world, different artistic experiences; "
                  f"never one house look; more or fewer if the world warrants), one Chapter Barrier, two short films with sound plans (apparel comes later, do not plan it now). "
                  f"Variety SUGGESTIONS from code (optional provocations; overrule freely): {json.dumps(sugg)}. INFLUENCES you may cite or ignore (real practitioners and traditions; never copy, translate their method into this world): {json.dumps(_influences(14, len(json.dumps(world))))}. "
                  f"FINISHING RECIPES (tools you may specify per piece, or none; recipe_params e.g. {{\"inks\": [hex...]}} for ink_set/linocut): {', '.join(recipes.RECIPES)}. Models do not honour print media (woodcut, linocut, engraving, risograph): choose those recipes to make the medium true. "
                  f"Recurring cast, places or objects need a 'bible' entry and 'continuity' ids on every still that shows them. Choose edition typography from the FONT MENU (it is not limited to the house type): {json.dumps(_font_menu())}. "
                  f"Return JSON {{\"approach\": {PLAN_SCHEMA}}}\n\nWORLD: {json.dumps(world)[:4500]}\nIDENTITY: {json.dumps(identity)[:2500]}", edition=edition)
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
