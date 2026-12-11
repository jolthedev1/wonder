"""Editorial world development: research pack -> world bible (premise, logic, tone, inhabitants, places, objects, rituals, 8-16 piece opportunities, apparel opportunities, Barrier idea)
-> art-direction identities (several DISTINCT interpretations of one premise) -> the production plan the art director writes (pieces, apparel, films) with variety SUGGESTIONS from code."""
import json
from . import crew, research, variety

PIECE_SCHEMA = ('{"identity": {"name":..., "emotional_register":..., "palette":[hex...], "type_pairing":..., "motifs":[...], "photographic_vocabulary":..., "illustration_vocabulary":..., "constraints":[...]}, '
                '"stills": [{"id":"s01", "department": "photography|illustration|graphic", "slot": "what this piece is in the edition", "assignment": "the moment/subject", "potential": "high|normal|low", '
                '"brief": {"prompt":..., "medium":..., "tradition":..., "aspect":"4:5", "recipe":"none or a finishing recipe", "recipe_strength":1.0, "ref_terms":[...], "use_refs":false, "constraints":[...]}}], '
                '"barrier": {"prompt":..., "medium":..., "title":..., "edition_label":...}, '
                '"apparel": [{"id":"a1", "name":..., "garment":"tee|hoodie|crewneck|cap", "colour":"#hex", "placement":"...", "technique":"embroidery|screenprint|dtg|patch", "content":"image|type-led|insignia|no image", '
                '"plate_prompt": "art plate on a flat plain background, no lettering", "rationale": "why a person would want to WEAR this", "variants":[{"colour":..., "placement":..., "scale":1.0}]}], '
                '"films": [{"id":"f1", "still": "s01", "seconds": 4, "technique": "ken_burns|i2v_draft_480p", "motion_prompt":..., "sound": {"bed": {"kind": "room|wind|rain", "gain": 0.4}, "hits": [{"t": 1.0, "what": "tap|thunk|whoosh|chime|footstep", "gain": 0.7}]}}], '
                '"captions": "to be written separately"}')


def research_pack(premise, edition):
    anchor = (premise.get("_tuple") or {}).get("anchor", premise["stranger"])
    try: srcs = research.wikipedia_extract(anchor)
    except Exception: srcs = []
    r = crew.call("researcher", f"Territory: {anchor}. Premise: {premise['stranger']}. Public extracts follow (with URLs). Compress into a vocabulary pack of real specifics (terms, roles, objects, rituals, places, textures, visual traditions, true surprises); "
                  "mark anything unsupported as 'unsure'. Return JSON {\"territory\":..., \"specifics\": {\"terms\":[],\"roles\":[],\"objects\":[],\"rituals\":[],\"places\":[],\"visual_traditions\":[],\"details\":[]}}\n\n" + json.dumps(srcs)[:5000], edition=edition)
    r["sources"] = [{"url": s.get("url"), "licence": s.get("licence")} for s in srcs]; return r


def bible(premise, pack, edition):
    return crew.call("world_builder", f"Build this world.\nPremise: {premise['stranger']}\nThe single image: {premise.get('image')}\nThe transformation: {premise.get('transformation')}\nVocabulary pack: {json.dumps(pack.get('specifics'))[:4000]}\n\n"
                     "Plan 8-16 editorial pieces, each a specific moment (not a category), varied in subject, scale, mood and medium opportunity; not every piece shows the transformation. Include an honest thinness verdict. "
                     "Return JSON {\"bible\": {\"name\":..., \"premise\":..., \"familiar\":..., \"extraordinary\":..., \"cast\":[], \"places\":[], \"rituals\":[], \"objects\":[], \"sounds\":[], \"palette_and_light\":..., \"tone\":..., \"commercial_identity\":...}, "
                     "\"beats\": [one line each], \"thin\": \"is this rich enough for 8-16 varied pieces? what repeats?\", \"apparel_hints\": [4-6 garment ideas], \"barrier\": \"a poster idea\"}", edition=edition)


def identities(world, edition, n=3):
    """Several genuinely different artistic interpretations of the SAME premise (different photographic traditions, illustration vocabulary, palette, type, motion language)."""
    r = crew.call("art_director2", f"Write {n} DISTINCT art-direction identities for this world: they must differ in photographic tradition, illustration vocabulary, palette logic, type, and motion language, not just adjectives. "
                  "Each: a name, the artistic argument (why this serves the world), key traditions, palette hexes, what would make it exceptional, what it risks. Return JSON {\"approach\": [{\"name\":..., \"argument\":..., \"traditions\":[], \"palette\":[], \"frame_prompts\": [4 image prompts for cheap mood frames, varied scale]}]}\n\n" + json.dumps(world)[:5000], edition=edition)
    ap = r["approach"] if isinstance(r["approach"], list) else [r["approach"]]
    return ap[:n]


def plan(world, identity, edition, n_stills=10):
    """The art director writes the whole production plan INSIDE the chosen identity. Code supplies variety suggestions and challenges; the art director may ignore them."""
    sugg = [s["suggestion"] for s in variety.suggest(n_stills, seed=len(json.dumps(world)))]
    r = crew.call("art_director2", f"Write the production plan for this edition inside the chosen identity. {n_stills} stills across photography/illustration/graphic (varied medium, scale, mood: one world, different artistic experiences; "
                  f"never one house look), one Chapter Barrier, FOUR apparel products designed garment-first (people must want to wear them; type-led or no-image garments are welcome; not souvenirs), two short films with sound plans. "
                  f"Variety SUGGESTIONS from code (optional provocations, you have full discretion and may overrule them): {json.dumps(sugg)}. Known defaults to challenge: {json.dumps(variety.vocab()['defaults_to_challenge'])}. "
                  f"Return JSON {{\"approach\": {PIECE_SCHEMA}}}\n\nWORLD: {json.dumps(world)[:4500]}\nIDENTITY: {json.dumps(identity)[:2500]}", edition=edition)
    return r["approach"]
