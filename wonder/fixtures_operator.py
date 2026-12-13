"""LABELLED FIXTURE DIRECTOR for no-spend validation of the operator platform. It is NOT creative work and NOT a model: a fixed script that drives the real
toolkit end to end (knowledge, references, generation, finishing, presentation, Barrier, profile, critique, apparel, film, sound, validation, Review Pack)
so every tool, the session loop, persistence, cancellation, resumption and HQ can be exercised in WONDER_MOCK=1 mode. All words it writes say FIXTURE."""
import json
from . import llm

_n = [0]


def _call(_tool, **args):
    _n[0] += 1
    return {"id": f"fx{_n[0]}", "type": "function", "function": {"name": _tool, "arguments": json.dumps(args)}}


def _results(messages):
    """name -> list of parsed tool results, in order."""
    out = {}
    for m in messages:
        if m.get("role") == "tool":
            try: out.setdefault(m.get("name"), []).append(json.loads(m["content"]))
            except (ValueError, TypeError): out.setdefault(m.get("name"), []).append({"raw": m.get("content")})
    return out


def _turn(messages):
    return sum(1 for m in messages if m.get("role") == "assistant")


def _say(text, calls):
    return {"role": "assistant", "content": text, "tool_calls": calls} if calls else {"role": "assistant", "content": text}


def _blank(R):
    rows = (R.get("garments_search") or [{}])[-1].get("blanks") or []
    return next((r["name"] for r in rows if any(k in s.lower() for k in ("dtg", "digital print") for s in (r.get("services") or []))), rows[0]["name"] if rows else "unknown blank")


def _edition_pieces(e, k):
    w = ["FIXTURE premise", "FIXTURE scene"][k % 2]
    return [_call("edition_update", edition=e, fields={"premise": f"[FIXTURE] {w} {k + 1}", "overview": "[FIXTURE] overview", "art_direction": "[FIXTURE] art direction", "palette": ["#1e2c22", "#f2c14e", "#b8392b"],
                                                       "production_estimate": {"usd": 3.0, "basis": "[FIXTURE] estimate"}},
                  process_note="[FIXTURE] explored two territories, kept one"),
            _call("image_generate", edition=e, asset="s1", prompt=f"[FIXTURE] still one {k}", aspect_ratio="4:5"),
            _call("image_generate", edition=e, asset="s2", prompt=f"[FIXTURE] still two {k}", model="black-forest-labs/flux-3-1-image", aspect_ratio="3:4"),
            _call("image_generate", edition=e, asset="s2", prompt=f"[FIXTURE] still two, second try {k}", aspect_ratio="3:4"),
            _call("image_generate", edition=e, asset="pano", prompt=f"[FIXTURE] panorama {k}", aspect_ratio="21:9", kind="panorama"),
            _call("image_generate", edition=e, asset="plate", prompt=f"[FIXTURE] garment plate {k}", kind="plate")]


def proposals(messages):
    R = _results(messages); t = _turn(messages); eds = [r["edition"] for r in R.get("edition_create", []) if r.get("edition")]
    if t == 0:
        return _say("[FIXTURE] Declaring the task, then reading the routed guidance, references and register.",
                    [_call("task_declare", mode="proposals", target="three new editions", deliverable="[FIXTURE] proposal packets"), _call("knowledge_index")]
                    + [_call("knowledge_read", path=n) for n in ("home", "01", "02", "03", "04", "05", "07", "09", "11")]
                    + [_call("references", show=True), _call("register_read", query="antarctic", show=True), _call("register_read"), _call("spend_status"), _call("knowledge_search", query="barrier")])
    if t == 1: return _say("[FIXTURE] Three territories.", [_call("edition_create", title=f"FIXTURE proposal {c}") for c in "ABC"])
    if t == 2: return _say("", [c for k, e in enumerate(eds) for c in _edition_pieces(e, k)])
    if t == 3:
        return _say("[FIXTURE] Finishing, choosing versions, presenting.", [c for k, e in enumerate(eds) for c in (
            _call("image_finish", edition=e, asset="s1", recipe=["kodachrome", "riso", "linocut"][k], strength=0.7), _call("choose_version", edition=e, asset="s2", version=1, why="[FIXTURE] first try was stronger"),
            _call("inspect", edition=e, media=["s1", "s2@v2", "knowledge/references/brief_p1_1.jpg"]),
            _call("place", edition=e, asset="s1", role="hero", caption="[FIXTURE] caption one", purpose="[FIXTURE] opens the edition", presentation={"mode": "full_bleed", "signature": "small", "corner": "br"}),
            _call("place", edition=e, asset="s2", role="post", caption="[FIXTURE] caption two", purpose="[FIXTURE] second voice", presentation={"mode": ["thin_border", "framed", "full_bleed"][k], "caption": "FIXTURE"}),
            _call("place", edition=e, asset="t1", role="post", caption="[FIXTURE] typographic", purpose="[FIXTURE] a pause", presentation={"mode": "typographic", "text": f"FIXTURE words {k}", "paper": "#f4efe4", "ink": "#1e2c22"}),
            _call("barrier_make", edition=e, panorama="pano", title=f"FIXTURE {k}", edition_label="Proposal", idea="[FIXTURE] barrier idea"),
            _call("set_status", edition=e, asset="s1", status="accepted", why="[FIXTURE]"))])
    if t == 4: return _say("[FIXTURE] Apparel against the real catalogue.", [_call("garments_search", query="t shirt")])
    if t == 5:
        b = _blank(R)
        return _say("", [c for k, e in enumerate(eds) for c in (
            _call("artwork_prepare", edition=e, asset="plate", operation="cutout"), _call("garment_check", blank=b, technique="dtg", colour="White"),
            _call("product_define", edition=e, key="tee", name=f"[FIXTURE] tee {k}", garment="tee", blank=b, technique="dtg", colour_name="White", colour_hex="#f4f1ea", plate="plate", placement="chest", print_width_in=10, retail_usd=48, rationale="[FIXTURE]"))])
    if t == 6: return _say("[FIXTURE] Looking at the whole profile.", [_call("profile_render", editions=eds, include_references=True, name="proposals")])
    if t == 7:
        ph = (R.get("profile_render") or [{}])[-1].get("phone")
        return _say("", [_call("critique", edition=eds[0], media=[ph, f"{eds[1]}:s1", f"{eds[2]}:s1"], question="[FIXTURE] Which of these proposals reads as a Wonder publication, and which piece does not earn its place?")]
                    + [_call("critique", edition=e, media=["s1", "s2", "barrier_final"], question="[FIXTURE] Does this edition cohere?") for e in eds[1:]])
    if t == 8: return _say("", [_call("edition_validate", edition=e) for e in eds]
                           + [_call("register_update", edition=e, fields={"lenses": "[FIXTURE] lens", "nearest_similar": "[FIXTURE] ref-001", "differences": "[FIXTURE] differs"}, note="[FIXTURE] proposal") for e in eds]
                           + [_call("lesson_record", lesson="[FIXTURE] lesson", observation="[FIXTURE] observation", label="hypothesis", edition=eds[0])])
    if t == 9: return _say("", [_call("edition_build", edition=e) for e in eds])
    refused = (R.get("finish_session") or [{}])[-1]
    if refused.get("error"):
        return _say("[FIXTURE] finishing honestly", [_call("finish_session", report="[FIXTURE] Proposals not complete.", incomplete=True, missing=refused.get("missing") or ["[FIXTURE]"])])
    return _say("[FIXTURE] done", [_call("finish_session", report=f"[FIXTURE] Three proposals built: {', '.join(eds)}.")])


def production(messages, eid):
    R = _results(messages); t = _turn(messages)
    if t == 0:
        return _say("[FIXTURE] Reading the selected proposal and the routed guidance.",
                    [_call("task_declare", mode="production", target=eid, deliverable="[FIXTURE] full packet")]
                    + [_call("knowledge_read", path=n) for n in ("01", "03", "04", "05", "06", "07", "08", "09", "11")]
                    + [_call("edition_read", edition=eid), _call("register_read", ids=[eid]), _call("garments_search", query="t shirt"), _call("analytics_summary", edition=eid)])
    if t == 1:
        b = _blank(R)
        return _say("", [_call("image_generate", edition=eid, asset="s3", prompt="[FIXTURE] still three", aspect_ratio="4:5"), _call("image_generate", edition=eid, asset="s4", prompt="[FIXTURE] still four", aspect_ratio="1:1"),
                         _call("image_generate", edition=eid, asset="plate2", prompt="[FIXTURE] second plate", kind="plate"),
                         _call("type_artwork", edition=eid, asset="lockup", spec={"w_in": 10, "h_in": 4, "colors": ["#1e2c22"], "items": [{"type": "text", "text": "FIXTURE", "font": "playfair", "size_in": 1.2, "x": 0.5, "y": 0.5, "italic": True}]}),
                         _call("product_define", edition=eid, key="crew", name="[FIXTURE] crewneck", garment="crewneck", blank=b, technique="dtg", colour_name="White", colour_hex="#efe9dc", plate="lockup", print_width_in=10, retail_usd=88, rationale="[FIXTURE]")])
    if t == 2:
        return _say("", [_call("place", edition=eid, asset="s3", role="post", order=4, caption="[FIXTURE] caption three", alt="[FIXTURE] alt", purpose="[FIXTURE]", presentation={"mode": "full_bleed"}),
                         _call("place", edition=eid, asset="s4", role="post", order=5, caption="[FIXTURE] caption four", alt="[FIXTURE] alt", purpose="[FIXTURE]", presentation={"mode": "thin_border", "border": 0.012}),
                         _call("film_make", edition=eid, asset="film1", still="s1", method="ken_burns", seconds=4),
                         _call("sound_make", edition=eid, asset="snd1", plan={"bed": {"kind": "room", "gain": 0.5}, "hits": [{"t": 1.0, "what": "chime", "gain": 0.6}]}, seconds=4),
                         _call("film_make", edition=eid, asset="film2", still="s3", method="generate", prompt="[FIXTURE] motion", seconds=4),
                         _call("image_edit", edition=eid, asset="s4", source="s4", instruction="[FIXTURE] targeted edit"),
                         _call("product_define", edition=eid, key="spare", name="[FIXTURE] spare", garment="tee", blank=_blank(R), technique="dtg", colour_name="White", colour_hex="#ffffff", plate="lockup", rationale="[FIXTURE]"),
                         _call("product_remove", edition=eid, key="spare")])
    if t == 3:
        return _say("", [_call("film_finish", edition=eid, asset="film1_final", film="film1", sound="snd1", caption="[FIXTURE] film", purpose="[FIXTURE]"),
                         _call("profile_render", editions=[eid], include_references=True, name="production")])
    if t == 4:
        ph = (R.get("profile_render") or [{}])[-1].get("phone")
        return _say("", [_call("critique", edition=eid, media=[ph, "crew_mockup"], question="[FIXTURE] Is this edition ready for the owner?"), _call("edition_validate", edition=eid)])
    if t == 5: return _say("", [_call("inspect", edition=eid, media=["film1_final", "snd1"]), _call("edition_build", edition=eid, schedule_start="2027-01-04"),
                                _call("register_update", edition=eid, fields={"formats": "[FIXTURE] stills, film, typography"}, note="[FIXTURE] produced")])
    if t == 6: return _say("[FIXTURE] done", [_call("finish_session", report=f"[FIXTURE] Edition {eid} produced.")])
    refused = (R.get("finish_session") or [{}])[-1]
    return _say("[FIXTURE] finishing honestly", [_call("finish_session", report=f"[FIXTURE] Edition {eid} produced, not ready.", incomplete=True, missing=refused.get("missing") or ["[FIXTURE]"])])


def modes(messages):
    """Exercise the deterministic operating rules: declare first, delegation, no paid media in ideas, the ideas contract."""
    t = _turn(messages)
    if t == 0: return _say("", [_call("edition_create", title="FIXTURE too early"), _call("task_declare", mode="end_to_end", deliverable="[FIXTURE]"),
                                _call("task_declare", mode="ideas", deliverable="[FIXTURE] shortlist"), _call("image_generate", edition="nope", asset="a", prompt="[FIXTURE]")])
    if t == 1: return _say("", [_call("finish_session", report="[FIXTURE] too short")])
    if t == 2: return _say("", [_call("knowledge_read", path=n) for n in ("01", "02", "03", "04", "05", "07", "09", "11")])
    return _say("", [_call("finish_session", report="[FIXTURE] Idea shortlist. " + "[FIXTURE] premise, appeal, differentiation, depth and product potential. " * 5)])


def ask_first(messages):
    t = _turn(messages)
    if t == 0: return _say("", [_call("ask_owner", question="[FIXTURE] Should the edition lean towards winter or summer?")])
    return _say("[FIXTURE] Thanks, noted. Nothing else to do in this fixture.", [])


def feedback(messages, eid, target):
    """Owner feedback from HQ: a change session that makes a new version beside the incumbent and rebuilds. FIXTURE words only."""
    t = _turn(messages); R = _results(messages); asset = target if target and not target.startswith(("product:", "mosaic")) else "s1"
    if t == 0: return _say("[FIXTURE] Acting on the owner's feedback.", [_call("task_declare", mode="change", target=f"{eid}/{asset}", deliverable="[FIXTURE] a new version"), _call("knowledge_read", path="05")])
    if t == 1: return _say("", [_call("knowledge_read", path="04"), _call("knowledge_read", path="07"), _call("knowledge_read", path="09")])
    if t == 2: return _say("", [_call("image_edit", edition=eid, asset=asset, source=asset, instruction="[FIXTURE] apply the owner's note, keep the subject"),
                                _call("edition_update", edition=eid, process_note=f"[FIXTURE] new version of {asset} beside the incumbent, per owner feedback")])
    if t == 3: return _say("", [_call("edition_build", edition=eid)])
    if t == 4: return _say("[FIXTURE] done", [_call("finish_session", report=f"[FIXTURE] Made a new version of {asset}; the incumbent is kept. Approvals on {asset} are affected.")])
    refused = (R.get("finish_session") or [{}])[-1]
    return _say("", [_call("finish_session", report="[FIXTURE] change not complete", incomplete=True, missing=refused.get("missing") or ["[FIXTURE]"])])


def director(messages, tools):
    first = next((m["content"] for m in messages if m.get("role") == "user" and isinstance(m.get("content"), str)), "")
    if "FIXTURE-ASK" in first: return ask_first(messages)
    if "FIXTURE-MODES" in first: return modes(messages)
    if "The owner's feedback on" in first:
        eid = first.split("in edition '", 1)[1].split("'", 1)[0]; tgt = first.split("feedback on '", 1)[1].split("'", 1)[0] if "feedback on '" in first else None
        return feedback(messages, eid, tgt)
    if "selected edition '" in first: return production(messages, first.split("selected edition '", 1)[1].split("'", 1)[0])
    return proposals(messages)


def critic(user, images, system):
    return f"[FIXTURE CRITIC] Saw {len(images)} image(s). Placeholder verdict for testing; not a judgment."


def install():
    llm.MOCK_TURN = director
    llm.MOCK_HANDLERS["operator_critic"] = critic
