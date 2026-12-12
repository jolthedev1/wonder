"""Edition manifest for operator editions: DERIVED from the director's draft (draft.json) and the versioned store, never hand-typed. Produces the same edition.json the
Review Pack, HQ, storefront preview, manufacturing and publication code already read (schema 1), plus deterministic validation of what the owner may be shown."""
import json, shutil, time
from datetime import datetime, timezone
from pathlib import Path
from . import llm, garments, mfg, profile, toolkit
from .store import Store

ROOT = Path(__file__).resolve().parent.parent
CONFIRM = "needs confirmation"


def _rel(edir, p): return str(Path(p).resolve().relative_to(Path(edir).resolve()))


def _copy(edir, S, aid, name=None):
    p = S.path(aid)
    if not p: return None
    d = edir / "assets" / "out"; d.mkdir(parents=True, exist_ok=True); dst = d / (name or f"{aid}{p.suffix}"); shutil.copyfile(p, dst); return _rel(edir, dst)


def validate(eid):
    """Blocking problems and warnings, by rule (no taste here)."""
    d = toolkit.draft(eid); edir = toolkit._edir(eid); S = Store(edir); B, W = [], []
    prod = d.get("stage") == "production"
    if d.get("stage") == "asset":                        # a single-asset task (page 05): no edition gates, only the asset itself
        acc = [i for i in S.ids() if S.asset(i)["status"] == "accepted"]
        if not acc: B.append("no accepted asset (inspect it, then set_status accepted)")
        if not any(c.get("media") and toolkit.family(c.get("model")) != toolkit.family(c.get("director")) for c in d.get("critiques", [])): W.append("no independent critique on record")
        if any(any(v.get("model") for v in S.versions(i)) for i in acc): W.append("generated assets are experimental, not commercially cleared")
        if llm.mock(): W.append("FIXTURE RUN: placeholder media and scripted model replies, not creative output")
        return {"ok": not B, "blockers": B, "warnings": W}
    for k in ("title", "premise"):
        if not str(d.get(k) or "").strip(): B.append(f"missing {k}")
    posts = [p for p in d["pieces"] if p["role"] in ("hero", "post")]
    if not posts: B.append("no pieces placed in the publication")
    if d.get("stage") == "proposal" and not d.get("production_estimate"): W.append("no production estimate for the full edition (proposal packet, page 09)")
    if posts and not any(p["role"] == "hero" for p in posts): W.append("no hero piece chosen")
    for p in posts:
        a = S.asset(p["asset"])
        if not a: B.append(f"{p['asset']}: placed but not in the store"); continue
        if a["status"] == "rejected": B.append(f"{p['asset']}: placed but marked rejected")
        if not (edir / "assets" / "posts" / f"{p['asset']}.jpg").exists(): B.append(f"{p['asset']}: presented post missing (place it again)")
        if not p.get("caption"): (B if prod else W).append(f"{p['asset']}: no caption" + (" (required before publication)" if prod else ""))
        if not p.get("purpose"): W.append(f"{p['asset']}: no editorial purpose stated")
    crit = [c for c in d.get("critiques", []) if c.get("media") and toolkit.family(c.get("model")) != toolkit.family(c.get("director"))]
    if not crit: B.append("no independent critique (different model family, actual images) on record for this edition")
    bar = d.get("barrier") or {}
    if not bar.get("panels"): (B if prod else W).append("no Chapter Barrier" + (" (Wonder's signature format)" if prod else " yet"))
    if prod and not d.get("products"): W.append("no apparel defined")
    for pr in d.get("products", []):
        blank = garments.resolve(pr.get("blank"))
        if not blank: B.append(f"product {pr['key']}: blank '{pr.get('blank')}' not found in the catalogue"); continue
        if pr.get("garment") and not garments._is(blank, pr["garment"]): W.append(f"product {pr['key']}: defined as a {pr['garment']} but the blank '{blank['name']}' does not look like one")
        chk = garments.check(blank, pr.get("technique"), colour=pr.get("colour_name"))
        B += [f"product {pr['key']}: {x}" for x in chk["blockers"]]; W += [f"product {pr['key']}: {x}" for x in chk["warnings"] + [f"{CONFIRM}: {n}" for n in chk["needs_confirmation"]]]
        if not blank.get("confirmed"): W.append(f"product {pr['key']}: catalogue row is public-page data, not the live Apliiq API ({CONFIRM})")
        if not pr.get("retail_usd"): W.append(f"product {pr['key']}: retail price {CONFIRM}")
        if not S.path(f"{pr['key']}_mockup"): B.append(f"product {pr['key']}: no mockup")
    gen = [i for i in S.ids() if any(v.get("model") for v in S.versions(i))]
    if gen: W.append(f"{len(gen)} generated assets are experimental, not commercially cleared")
    if llm.mock(): W.append("FIXTURE RUN: placeholder media and scripted model replies, not creative output")
    return {"ok": not B, "blockers": B, "warnings": W}


def _knowledge(d):
    """Which institutional guidance this edition was made with (page 12: record the snapshot revision against each task)."""
    from . import notion, operate
    read = []
    for sid in d.get("sessions", []) + [s for s in _sessions_touching(d["id"]) if s not in d.get("sessions", [])]:
        f = operate.SESSIONS / str(sid) / "session.json"
        if f.exists(): read += json.loads(f.read_text()).get("knowledge_read", [])
    return {"revision": d.get("knowledge_revision"), "current": notion.status().get("revision"), "pages_read": list(dict.fromkeys(read))}


def _sessions_touching(eid):
    f = ROOT / "editions" / eid / "log.jsonl"
    return list(dict.fromkeys(json.loads(l).get("session") for l in f.read_text().splitlines() if l.strip() and json.loads(l).get("session"))) if f.exists() else []


def build(eid, schedule_start=None):
    d = toolkit.draft(eid); edir = toolkit._edir(eid); S = Store(edir); v = validate(eid)
    posts = [p for p in d["pieces"] if p["role"] in ("hero", "post")]
    post_file = lambda p: _rel(edir, edir / "assets" / "posts" / f"{p['asset']}.jpg") if (edir / "assets" / "posts" / f"{p['asset']}.jpg").exists() else None
    state = lambda aid: (S.asset(aid) or {}).get("status", "pending")
    media = [{"id": p["asset"], "type": "image", "file": post_file(p), "raw": _copy(edir, S, p["asset"]) if S.path(p["asset"]) else None, "format": f"{p['presentation'].get('mode')} ({state(p['asset'])})",
              "purpose": p.get("purpose", ""), "caption": p.get("caption", ""), "alt": p.get("alt", ""), "presentation": p["presentation"]} for p in posts if post_file(p)]
    for f in d.get("films", []):
        if S.path(f["asset"]): media.append({"id": f["asset"], "type": "video", "file": _copy(edir, S, f["asset"]), "purpose": f.get("purpose", ""), "caption": f.get("caption", ""), "alt": ""})
    bar = {}
    if (d.get("barrier") or {}).get("panels"):
        b = d["barrier"]; bar = {"idea": b.get("idea", ""), "finished": _copy(edir, S, "barrier_final"), "panorama": _copy(edir, S, b["panorama"]) if S.path(b["panorama"]) else None,
                                 "tiles": b["panels"], "order": ["panel 3", "panel 2", "panel 1"]}
    products = []
    for pr in d.get("products", []):
        key = pr["key"]; mock = S.path(f"{key}_mockup"); plate = S.path(pr["plate_asset"]) if pr.get("plate_asset") else None; pkg = None
        if plate and mock:
            meta = ((S.head(pr["plate_asset"]) or {}).get("provenance") or {}).get("meta") or {}
            try: pkg = mfg.package(edir, key, pr, plate, mock, plate_meta=meta)
            except Exception as ex: pkg = {"error": f"{type(ex).__name__}: {str(ex)[:200]}"}
        P = (pkg or {}).get("package") or {}
        products.append({"key": key, "name": pr.get("name", key), "category": pr.get("garment"), "rationale": pr.get("rationale", ""), "state": state(f"{key}_mockup"), "package_ready": bool((pkg or {}).get("ready")),
                         "package_error": (pkg or {}).get("error"), "mockups": [{"file": _copy(edir, S, f"{key}_mockup"), "caption": "INDICATIVE flat-lay (not the supplier blank)"}] if mock else [], "colorway": pr.get("colour_name"),
                         "supplier": {"name": "Apliiq", "garment": (P.get("blank") or {}).get("name"), "sku": (P.get("blank") or {}).get("style_number"), "fabric": (P.get("blank") or {}).get("fabric"),
                                      "sizes": ", ".join(P["sizes"]) if isinstance(P.get("sizes"), list) else P.get("sizes"), "url": None},
                         "decoration": {"method": (P.get("decoration") or {}).get("apliiq_service") or pr.get("technique"), "placement": pr.get("placement"),
                                        "size": ("%.1f x %.1f in" % tuple(P["decoration"]["print_size_in"])) if (P.get("decoration") or {}).get("print_size_in") else None},
                         "artwork": ({"png": f"manufacturing/{key}/{P['files']['png']}", "svg": f"manufacturing/{key}/{P['files']['svg']}" if "svg" in P.get("files", {}) else None, "package": _rel(edir, pkg["zip"]), "status": P.get("artwork_status")} if P else {}),
                         "pricing": {"retail": pr.get("retail_usd"), "cost": ((P.get("pricing") or {}).get("cost_build_up") or {}).get("total"), "cost_is_estimate": True, "margin": ((P.get("pricing") or {}).get("margin") or {}).get("margin_usd")},
                         "preflight": P.get("preflight")})
    pre = v["blockers"] if d.get("stage") == "production" else v["warnings"]     # proposals carry PRELIMINARY apparel: print readiness blocks production, not the proposal
    tag = "" if d.get("stage") == "production" else " (preliminary apparel: blocks production, not this proposal)"
    for p in products:                                  # manufacturing preflight (resolution, colours, print area) is part of validation once packages exist
        for x in (p.get("preflight") or {}).get("blockers", []): pre.append(f"product {p['key']}: {x}{tag}")
        if p.get("package_error"): pre.append(f"product {p['key']}: manufacturing package failed: {p['package_error']}{tag}")
    v["ok"] = not v["blockers"]
    tiles = toolkit.edition_tiles(eid); gfile = None
    if tiles:
        g = edir / "assets" / "out" / "grid.jpg"; profile.render(tiles, g, width=1170, header=True); gfile = _rel(edir, g)
    rows = [r for r in llm.ledger_rows() if r.get("edition") == eid]
    est = round(sum(float(r.get("cost") or 0) for r in rows if r.get("estimated")), 4); meas = round(sum(float(r.get("cost") or 0) for r in rows if not r.get("estimated")), 4)
    stage = d.get("stage", "proposal")
    status = (("PROPOSAL" if stage == "proposal" else "PRODUCTION") + (": ready for owner review" if v["ok"] else f": {len(v['blockers'])} blocking problem(s)") + (" [FIXTURE RUN]" if llm.mock() else ""))
    sched = [{"date": f"day {i + 1}", "time": "09:00", "tz": "owner local (needs confirmation)", "platform": "Instagram (dry run until authorised)", "asset": t["id"].split(".", 1)[-1], "format": "image",
              "caption": next((p.get("caption", "") for p in posts if p["asset"] == t["id"].split(".", 1)[-1]), f"Chapter: {d.get('title', '')}" if "barrier" in t["id"] else "")} for i, t in enumerate(reversed(tiles))]
    ed = {"schema": 1, "id": eid, "kind": "normal", "operator": True, "stage": stage, "title": d.get("title", eid), "tagline": d.get("tagline", ""), "status": status, "label": "",
          "premise": d.get("premise", ""), "overview": d.get("overview", ""), "rationale": d.get("rationale", ""), "consumer_experience": d.get("consumer_experience", ""), "art_direction": d.get("art_direction", ""),
          "palette": d.get("palette") or [], "typography": d.get("typography") or None,
          "hero": [{"file": post_file(p), "caption": p.get("caption", "")} for p in posts if p["role"] == "hero" and post_file(p)][:1],
          "products": products, "barrier": bar, "media": media, "grid": {"file": gfile}, "schedule": sched,
          "costs": {"total_usd": round(est + meas, 4), "measured_usd": meas, "estimated_usd": est, "by_discipline": llm.spent_by("discipline", edition=eid), "failed_calls": sum(1 for r in rows if r.get("failed"))},
          "critics": {f"critique {k + 1}": {c["model"]: {"batch": f"Q: {c['question']}\n\n{c['verdict']}"}} for k, c in enumerate(d.get("critiques", []))},
          "process_notes": [n["note"] for n in d.get("process_notes", [])], "validation": v,
          "weaknesses": v["blockers"], "open_issues": [w for w in v["warnings"] if "product" in w] + ["Supplier facts marked 'needs confirmation' must be confirmed by the owner in Apliiq"],
          "assumptions": ["Mockups are indicative flat-lays, not supplier renders", "Generated artwork is experimental, not commercially cleared"],
          "production": {"versions": {i: len(S.versions(i)) for i in S.ids()}, "cost_by_asset": S.cost_by_asset(), "sessions": d.get("sessions", [])}, "built": time.time(),
          "production_estimate": d.get("production_estimate"), "knowledge": _knowledge(d)}
    (edir / "edition.json").write_text(json.dumps(ed, indent=1))
    from . import register
    try: register.from_build(eid, ed)                    # the Edition Register stays true to the manifest (page 11)
    except Exception as ex: out_err = f"register: {type(ex).__name__}: {str(ex)[:200]}"
    else: out_err = None
    out = {"edition": eid, "status": status, "validation": v, "grid": gfile, "products": [(p["key"], p["package_ready"]) for p in products], **({"register_error": out_err} if out_err else {})}
    if schedule_start:
        from . import publication
        ts = datetime.fromisoformat(str(schedule_start)).replace(tzinfo=timezone.utc).timestamp(); out["schedule"] = publication.build_schedule(eid, ts)
    if stage == "production":
        from . import storefront
        try: storefront.build_site(eid); storefront.shopify_payloads(eid, write=True); out["storefront"] = "storefront/site/index.html (local preview; Shopify payloads are dry files)"
        except Exception as ex: out["storefront_error"] = f"{type(ex).__name__}: {str(ex)[:200]}"
    from . import reviewpack
    try: out["review_pack"] = reviewpack.build(eid)
    except Exception as ex: out["review_pack_error"] = f"{type(ex).__name__}: {str(ex)[:200]}"
    if gfile: out["_images"] = [(str(edir / gfile), "the edition's profile grid")]
    return out
