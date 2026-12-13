# Design

- `system.md`: the Wonder design system ("the clubhouse") for HQ and the storefront. Start here.
- `../../knowledge/design/research.md`: the research and licences behind it; `../../knowledge/design/vendor/`: vendored checklists (MIT / Apache-2.0).
- `../../.claude/skills/wonder-design/`: the Claude Code skill that applies it; `frontend-design/` beside it is Anthropic's general skill.
- `notion-proposal.md`: a short addition proposed for the owner's Notion (the platform never writes to Notion).
- `screenshots/`: `before/` (the previous HQ and storefront), `directions/` (the three explored directions), `after/` (this design), `qa/` (fixture
  screens with real imagery).

## Screenshots

```
python -m wonder.dev                                   # HQ with live reload on 127.0.0.1:8777
python -m wonder.shots --label after --sizes se,iphone15,promax,desktop
```

## Design-QA copy (proposal, pieces, apparel and decision screens without spending or touching real data)

The owner's `editions/` holds only real work. To see operator screens, make a throwaway copy in the scratchpad and run the fixture director there:

```
Q=<scratch dir>/qa
rsync -a --exclude .git --exclude .venv --exclude .env --exclude 'editions/*' --exclude sessions --exclude ledger.jsonl --exclude 'state/' ./ $Q/
rm -rf $Q/viewer $Q/shopify && ln -s $PWD/viewer $Q/viewer && ln -s $PWD/shopify $Q/shopify    # live HQ and theme files; code stays a real copy
cd $Q && WONDER_MOCK=1 WONDER_MOCK_CAP_USD=1000 python -m wonder.operate new "Create three extraordinary new edition proposals." --cap 50
python <repo>/docs/design/tools/qa_imagery.py $Q      # replaces the fixture placeholders with existing edition-002 imagery (copy only)
WONDER_MOCK=1 WONDER_PORT=8790 python -m wonder.server
```

Never symlink `wonder/` into the copy: modules resolve their root from their real path and would write into the real repository.
