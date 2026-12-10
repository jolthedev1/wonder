# Review Pack: canonical edition manifest (schema 2)

`editions/<id>/edition.json` is the **only** source of truth. `python -m wonder.reviewpack <id>` renders, from the same blocks:
`review-pack.html` (Wonder HQ page and shareable), `review-pack.pdf`, `exports/<id>-edition.zip`, per-product `exports/<key>-manufacturing.zip`, `exports/file_manifest.json` (sha256 of every referenced file). The PDF is never an input.
Every key is optional; missing data renders "Not yet produced." or "needs confirmation". Nothing is invented.

```
editions/<id>/
  edition.json            canonical manifest (this schema)
  review-pack.html|pdf    generated
  products/<key>/         artwork_source.*, artwork.svg, artwork_transparent.png, artwork_print_300dpi.png, mockup_*.jpg, placement.png
  chapter-barrier/        panorama, finished (code-applied masthead), barrier_{1,2,3}of3.png
  editorial/ films/ audio/   finished media (+ covers)
  publication/            grid.png, schedule in edition.json
  storefront/             local previews
  reviews/                critic outputs (raw JSON), owner feedback snapshots
  exports/                zips + file_manifest.json
  state/                  cached model outputs (reproducible reruns; gitignored caches allowed)
brand/                    canonical wordmark + kit (separate from editions)
```

Top-level keys: `schema, id, number, title, tagline, status, premise, overview, rationale, consumer_experience, art_direction, palette[], typography{}, hero[{file,caption}],
products[{key,name,category,rationale,mockups[{file,caption}],supplier{name,garment,sku,url,fabric,sizes},colorway,alt_colorways[],decoration{method,placement,size},artwork{source,svg,png,print_300dpi,status},pricing{retail,cost,cost_is_estimate,margin},verdict}],
barrier{idea,panorama,finished,tiles[],order[]}, media[{id,type,file,cover,format,purpose,caption,alt,product}], scenes[], motion, grid{file}, schedule[{date,time,tz,platform,asset,format,caption}],
storefront{previews[{file,caption}]}, costs{total_usd,by_discipline{},cap_usd}, economics{products[{name,retail,cost,fees,margin,basis}]}, critics{round:{critic:{...}}}, strengths[], weaknesses[], open_issues[], assumptions[]`.
`kind:"pitches"` manifests (Stage 2 style: `pitches[]`, optional `pitches_v2[]`) use the same renderer with a pitch-board layout.

Rules: artwork status distinguishes *conceptual* / *supplier-compatible* / *supplier-approved*; supplier facts are null until verified from the supplier; costs from the ledger are "verified", everything else "estimate".
