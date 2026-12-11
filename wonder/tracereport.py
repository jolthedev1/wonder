"""Production trace report: a single readable page (editions/<id>/production_trace.html) that lets the owner judge whether Wonder's creative DECISIONS were intelligent and whether its refinements IMPROVED the work.
Per asset: every version side by side with who made it (model, tool, cost), the critic's reasoning and verdict at each step, the decision log (interventions, keeps, rejections, owner actions), and the brief/rationale.
Plus: spend by role/department/model, the call log summary from trace.jsonl, and a refinement table (before to after). Facts only; judgments about quality stay with the owner and the critics."""
import html, json
from pathlib import Path
from . import llm
from .store import Store

ROOT = Path(__file__).resolve().parent.parent


def _tr(edir):
    f = Path(edir) / "trace.jsonl"
    return [json.loads(l) for l in f.read_text().splitlines()] if f.exists() else []


def build(eid, root=None):
    edir = Path(root or ROOT / "editions") / eid; S = Store(edir / "store") if (edir / "store").exists() else Store(edir); e = lambda x: html.escape(str(x))
    tr = _tr(edir); rows = [r for r in llm.ledger_rows() if r.get("edition") == eid]
    by_role, by_model = {}, {}
    for r in rows:
        for d, k in ((by_role, r.get("discipline")), (by_model, r.get("model"))):
            a = d.setdefault(k, [0, 0.0, 0]); a[0] += 1; a[1] += float(r.get("cost") or 0); a[2] += 1 if r.get("failed") else 0
    out = [f"<!DOCTYPE html><meta charset=utf-8><title>{e(eid)} production trace</title><style>body{{font:15px/1.5 system-ui;max-width:1100px;margin:30px auto;padding:0 20px;color:#1b2420;background:#fbf7ef}}"
           "h2{margin-top:40px;border-top:1px solid #ddd;padding-top:12px}.v{display:inline-block;vertical-align:top;margin:0 12px 12px 0;width:230px;font-size:12px}.v img{width:230px;border:1px solid #ccc}"
           ".head{outline:3px solid #2b6}table{border-collapse:collapse;font-size:13px}td,th{border-bottom:1px solid #ddd;padding:3px 10px 3px 0;text-align:left;vertical-align:top}pre{white-space:pre-wrap;font-size:12px;background:#fff;padding:8px;border:1px solid #ddd}</style>",
           f"<h1>{e(eid)}: production trace</h1><p>{len(tr)} traced model calls; {len(rows)} ledger rows; total ${sum(float(r.get('cost') or 0) for r in rows):.3f} (measured or estimated per row).</p>",
           "<h2>Spend by role</h2><table><tr><th>role</th><th>calls</th><th>failed</th><th>USD</th></tr>" + "".join(f"<tr><td>{e(k)}</td><td>{v[0]}</td><td>{v[2]}</td><td>{v[1]:.3f}</td></tr>" for k, v in sorted(by_role.items(), key=lambda kv: -kv[1][1])) + "</table>",
           "<h2>Spend by model</h2><table><tr><th>model</th><th>calls</th><th>failed</th><th>USD</th></tr>" + "".join(f"<tr><td>{e(k)}</td><td>{v[0]}</td><td>{v[2]}</td><td>{v[1]:.3f}</td></tr>" for k, v in sorted(by_model.items(), key=lambda kv: -kv[1][1])) + "</table>"]
    dec_all = S.decisions()
    out.append("<h2>Edition-level decisions</h2><table>" + "".join(f"<tr><td>{e(d['action'])}</td><td>{e(str(d.get('why', ''))[:600])}</td><td>{e(d.get('decision', ''))}</td></tr>" for d in dec_all if d.get("target") == "edition") + "</table>")
    improv = []
    for aid in S.ids():
        a = S.asset(aid)
        if a["kind"] in ("identity", "mood", "text"): continue
        vs = S.versions(aid); decs = S.decisions(aid)
        out.append(f"<h2>{e(aid)} <small>({e(a['kind'])}, {e(a['status'])}, {len(vs)} versions)</small></h2><p>{e(a['brief'].get('assignment') or a['brief'].get('rationale') or a['brief'].get('prompt', ''))[:700]}</p>")
        for v in vs:
            img = f"<img src='store/{e(aid)}/{e(v['file'])}'>" if v.get("file") and str(v["file"]).lower().endswith((".png", ".jpg", ".jpeg", ".webp")) else (f"<a href='store/{e(aid)}/{e(v['file'])}'>{e(v['file'])}</a>" if v.get("file") else "")
            vd = v.get("verdict") or {}; out.append(f"<div class='v {'head' if a['head'] == v['n'] else ''}'>{img}<br><b>v{v['n']}</b> {e(v['model'] or v['tool'])} ${v['cost']:.3f}<br>{e(str(vd.get('level', '')))} {e(str(v.get('notes', ''))[:200])}</div>")
        out.append("<table>" + "".join(f"<tr><td>{e(d['action'])}</td><td>{e(d.get('by', ''))}</td><td>{e(str(d.get('why', ''))[:900])}</td></tr>" for d in decs) + "</table>")
        lv = [(v["n"], (v.get("verdict") or {}).get("level")) for v in vs if (v.get("verdict") or {}).get("level")]
        if len(lv) > 1: improv.append((aid, lv))
    out.append("<h2>Refinements: did the level improve?</h2><table><tr><th>asset</th><th>critic level by version</th></tr>" + "".join(f"<tr><td>{e(a)}</td><td>{e(', '.join(f'v{n}: {l}' for n, l in lv))}</td></tr>" for a, lv in improv) + "</table>")
    out.append("<h2>Call log</h2><table><tr><th>t</th><th>kind</th><th>role</th><th>model</th><th>asset</th><th>note</th></tr>" + "".join(
        f"<tr><td>{r['ts'] - tr[0]['ts']:.0f}s</td><td>{e(r['kind'])}</td><td>{e(r['discipline'])}</td><td>{e(r['model'])}</td><td>{e(r.get('asset', ''))}</td><td>{e((r.get('error') or '')[:120])}</td></tr>" for r in tr) + "</table><p>Full prompts and responses: trace.jsonl (system prompts by hash in state/prompts).</p>")
    f = edir / "production_trace.html"; f.write_text("".join(out)); return str(f)


if __name__ == "__main__":
    import sys; print(build(sys.argv[1]))
