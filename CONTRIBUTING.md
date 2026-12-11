# Contributing to Surfaceo

Thanks for helping. Surfaceo's promise is **accuracy**, so contributions follow a few rules.

## Setup
```bash
git clone https://github.com/yawarabbassss/surfaceo-ai-seo-agent && cd surfaceo-ai-seo-agent
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest
```

## Adding or changing a check
1. Put it in the right module under `surfaceo/checks/` and return `Finding` objects with a stable `id`, the right severity, **evidence** and a concrete **fix**.
2. Plant the issue in `tests/fixtures/bad_site` and add its id to `PLANTED` in `tests/test_accuracy.py`.
3. Make sure `tests/fixtures/good_site` stays clean (`test_good_site_is_clean`).
4. Cite the source for any threshold (Google docs, web.dev, schema.org) in the PR description.

## Severity guide
critical = blocks indexing or AI retrieval · high = clear ranking or citation loss · medium = meaningful improvement · low = polish · info = context, not an error.

## Skills
Skills live in `skills/<name>/SKILL.md`. Keep them short, procedural and honest. No invented statistics, and say what isn't measured.

## Good first issues
Look for the `good first issue` label: new schema types, export column aliases, framework-specific fix snippets, translations.
