---
name: search-data-insights
description: Turn Google Search Console, GA4, Ahrefs, Semrush or SE Ranking data into SEO opportunities — striking-distance keywords, CTR gaps, cannibalization, content decay, weak-engagement landing pages, question queries and competitor keyword gaps. Works with any connected GSC/GA4/Ahrefs/Semrush MCP server or with CSV exports.
---

# Search data → opportunities

Surfaceo doesn't bundle data connectors. It is **compatible** with them:

| Source | How to get rows |
|---|---|
| Google Search Console | A GSC MCP server's search-analytics tool (dimensions query+page, last 28 days, plus the previous 28 days for decay), or the GSC Performance export CSV |
| GA4 | A GA4 MCP server's report tool (landingPage × sessions, engagementRate, keyEvents), or a GA4 export CSV |
| Ahrefs / Semrush / SE Ranking | Their official MCP servers' organic-keywords tools for a competitor domain, or an "Organic keywords" export |

Check which tools are in the session first. If none, ask the user for exports. Never fabricate rows.

## Run
- MCP: `search_data_opportunities(gsc_rows_json=..., gsc_previous_rows_json=..., ga4_rows_json=..., competitor_keywords_json=..., gsc_dimensions="query,page")`
- CLI: `surfaceo insights --gsc current.csv --gsc-previous previous.csv --ga4 ga4.csv --competitor rival-keywords.csv -o insights.json`

## What each list means → action
- `striking_distance` (positions 4–20 with impressions): on-page relevance, internal links with matching anchors, fuller intent coverage. Usually the fastest wins.
- `ctr_gaps` (CTR well below the **site's own** median at that position): rewrite title and description, add schema. `missed_clicks_est` uses that median; say so.
- `cannibalization`: choose a primary URL, merge or re-target the others.
- `decay`: refresh content, check SERP changes and indexing.
- `weak_engagement`: fix intent mismatch above the fold, add a clear CTA.
- `question_queries`: feed `aeo` (answer blocks, FAQ).
- `keyword_gaps`: content plan input. Verify intent before committing.

Present the top 10 actions across all lists, ranked by impressions or volume × ease. Cite the row data for each.
