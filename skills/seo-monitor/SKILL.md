---
name: seo-monitor
description: Recurring SEO/GEO monitoring with Surfaceo — snapshot audits, diff against the last run, flag regressions (new noindex, broken canonicals, blocked AI bots, schema breaks) after deploys or on a schedule, including CI. Use for "monitor my site", "check after deploy", weekly checks or regression alerts.
---

# Monitoring

- One-off comparison: `surfaceo monitor run <url>` (audits, snapshots and diffs against the previous snapshot). `surfaceo monitor diff <url>` re-reads the last two. MCP: `audit_site` saves snapshots automatically, and `monitor_changes(url)` diffs them.
- In CI after each deploy: see `examples/github-action-seo-monitor.yml`. `--fail-on-regression` exits with code 3 when a new critical/high issue appears, which blocks the merge or alerts the team.
- On a schedule: cron or Task Scheduler running `surfaceo monitor run <url> --format md -o weekly.md`. In Claude, a scheduled task can run the `/surfaceo:monitor` command.

Report as: score change, **regressions first** (with evidence), then new issues, then resolved ones (credit the work). Pair it with `ai-visibility` history for the GEO trend.
