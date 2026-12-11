"""Analytics read-back (architecture + read-only clients). After publication and sale, performance flows back into the learning ledger so the NEXT edition's art director sees what readers and buyers did:
Instagram insights (impressions, reach, saves, shares per media id) and Shopify orders/sessions per product (read scopes only). Everything is written to state/performance.jsonl as {edition, source, subject, metric, value, ts}
and summarised for the director by `summary(edition_or_all)`: facts with sample sizes, never conclusions. Inert without credentials and read authorisation; fixtures exist for tests."""
import json, time
from pathlib import Path
from . import integrations

ROOT = Path(__file__).resolve().parent.parent
F = ROOT / "state" / "performance.jsonl"
IG_METRICS = ("reach", "saved", "shares", "likes", "comments", "total_interactions", "views")


def _append(rows):
    F.parent.mkdir(exist_ok=True)
    with open(F, "a") as fh:
        for r in rows: fh.write(json.dumps({**r, "ts": time.time()}) + "\n")
    return len(rows)


def instagram(eid, media_ids):
    """Read insights for already-published media (scope meta_container_test is NOT enough: needs meta_publish-level token, read-only calls)."""
    from . import meta
    rows = []
    for mid in media_ids:
        r = integrations.call("meta_publish", "GET", f"{meta._base()}/{mid}/insights?metric={','.join(IG_METRICS)}", {}, None)
        for it in (r.get("data") or []):
            v = (it.get("values") or [{}])[0].get("value")
            if isinstance(v, (int, float)): rows.append({"edition": eid, "source": "instagram", "subject": mid, "metric": it.get("name"), "value": v})
    return _append(rows)


def shopify_sales(eid, product_gids, since_days=30):
    """Units and revenue per product from Shopify orders (read-only GraphQL)."""
    from . import shopify
    q = '''query($q:String!){ orders(first:100, query:$q){ edges{ node{ lineItems(first:50){ edges{ node{ quantity originalTotalSet{ shopMoney{ amount } } product{ id } } } } } } } } }'''
    since = time.strftime("%Y-%m-%d", time.gmtime(time.time() - since_days * 86400)); d = shopify.gql(q, {"q": f"created_at:>={since}"}); agg = {}
    for o in d["orders"]["edges"]:
        for li in o["node"]["lineItems"]["edges"]:
            n = li["node"]; pid = (n.get("product") or {}).get("id")
            if pid in product_gids:
                a = agg.setdefault(pid, [0, 0.0]); a[0] += n["quantity"]; a[1] += float(n["originalTotalSet"]["shopMoney"]["amount"])
    return _append([{"edition": eid, "source": "shopify", "subject": p, "metric": m, "value": v} for p, (u, r) in agg.items() for m, v in (("units", u), ("revenue_usd", round(r, 2)))])


def summary(eid=None):
    rows = [json.loads(l) for l in F.read_text().splitlines()] if F.exists() else []
    rows = [r for r in rows if eid in (None, r["edition"])]; out = {}
    for r in rows:
        k = (r["edition"], r["source"], r["metric"]); a = out.setdefault(k, {"n": 0, "sum": 0.0}); a["n"] += 1; a["sum"] += r["value"]
    return [{"edition": e, "source": s, "metric": m, "subjects": a["n"], "total": round(a["sum"], 2), "mean": round(a["sum"] / a["n"], 2)} for (e, s, m), a in sorted(out.items())] + ([{"note": "facts only: small samples, no causal claims"}] if rows else [])
