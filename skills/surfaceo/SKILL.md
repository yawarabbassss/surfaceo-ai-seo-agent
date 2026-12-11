---
name: surfaceo
description: Router and ground rules for all SEO, GEO (AI search), AEO, local SEO, schema, AI visibility and search-data work with the Surfaceo toolkit. Use whenever the user asks to audit, fix, optimise or track a website's visibility in Google or AI engines (ChatGPT, Perplexity, Gemini, AI Overviews, Copilot).
---

# Surfaceo — operating rules

Surfaceo is a measured toolkit, not a guessing machine. Scripts measure; you interpret, prioritise and write.

## Tools

Use whichever is available, in this order:
1. **MCP tools** from the `surfaceo` server (`audit_site`, `get_findings`, `plan_fixes`, `apply_fixes`, `track_ai_visibility`, `search_data_opportunities`, …).
2. **CLI**: `surfaceo <command>` (run `surfaceo --help`). If it's missing, run `/surfaceo:setup`.

Third-party data servers are **compatible, not bundled**. If the session has tools from a Google Search Console, GA4, Ahrefs, Semrush, SE Ranking or DataForSEO MCP server, pull their rows and pass them to `search_data_opportunities` (or save as CSV/JSON and run `surfaceo insights`). Never claim to have search volume, backlinks, rankings or traffic you did not get from a tool.

## Routing

| User wants | Skill |
|---|---|
| Full audit / "what's wrong with my site" | `seo-audit` |
| Crawl, index, speed, CWV, redirects, canonicals | `technical-seo` |
| Show up / get cited in ChatGPT, Perplexity, AI Overviews | `geo` |
| Featured snippets, PAA, voice, FAQ, direct answers | `aeo` |
| Google Maps, GBP, NAP, service areas, local pack | `local-seo` |
| Structured data | `schema-markup` |
| Content quality, briefs, E-E-A-T, refreshes | `content-eeat` |
| Brand mentions/citations in AI answers over time | `ai-visibility` |
| GSC/GA4/Ahrefs/Semrush data → opportunities | `search-data-insights` |
| Apply fixes | `seo-fix` |
| Recurring checks, regressions after deploys | `seo-monitor` |
| Client reports, white-label, proposals | `agency-reports` |

## Non-negotiable rules

- **Evidence or nothing.** Every issue you report must come from a tool result (finding id, URL, evidence). Quote the evidence. If you didn't measure it, say "not measured" instead of guessing.
- **No invented numbers.** No made-up traffic gains, rankings, "studies show" percentages, prices or timelines. Estimates must name their basis (e.g. "site's own median CTR at position 6").
- **Prioritise by impact.** Critical/high first, then quick wins, then planned work. Don't pad reports with low-severity noise.
- **Writes need approval.** Fixes run as a dry run first. Show the user the exact before → after for each change, and only apply with their explicit OK.
- **Respect the site owner.** Keep robots.txt respect on unless the user owns the site and asks otherwise. Keep crawls polite (`--delay` for small hosts).
- **Don't overstate GEO.** Nobody controls AI answers. Talk about *raising the odds* of being retrieved and cited, and measure it with `ai-visibility`.
- Severity scale: critical (blocks indexing/visibility), high (clear ranking or citation loss), medium (meaningful improvement), low (polish), info (context, not a problem).
