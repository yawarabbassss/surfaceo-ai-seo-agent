# Instructions for AI agents (Codex, Cursor, Copilot, Gemini CLI, Claude…)

This repository is **Surfaceo**, an SEO/GEO/AEO toolkit. When a user asks you to audit, fix or track a website's search or AI visibility:

1. Use the `surfaceo` CLI (`surfaceo --help`) or the `surfaceo-mcp` MCP tools. Install with `pip install -e ".[mcp]"` if missing.
2. Read the playbook for the task in `skills/<name>/SKILL.md` (start with `skills/surfaceo/SKILL.md`, which has routing and rules).
3. Report only measured findings with evidence. Never invent metrics, rankings, volumes or prices.
4. Fixes: dry run first, show before → after, apply only with explicit approval, keep backups.

Developing Surfaceo itself: run `pytest`. Each new check needs a planted bug in `tests/fixtures/bad_site`, an expectation in `tests/test_accuracy.py`, and must not fire on `tests/fixtures/good_site`.
