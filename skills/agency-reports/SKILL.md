---
name: agency-reports
description: Client-ready white-label SEO/GEO audit reports (HTML/Markdown, printable to PDF), monthly progress reports and audit-to-proposal generation for agencies and freelancers, with multi-client config. Use for client reports, white-label audits, proposals, pitches or monthly reporting.
---

# Agency mode

## Setup once
`surfaceo init` creates `surfaceo.config.json`. Fill in:
- `branding`: agency name, logo URL, website, email, colours (the HTML report uses them).
- `clients`: one entry per client: url, business (name, phone, areas), competitors, AI prompts.
- `proposal.packages`: your real packages and prices. Surfaceo never invents prices.

## Audit report
`surfaceo audit --client <slug> --snapshot --format html -o reports/<slug>-audit.html`, then open it in a browser and Print → Save as PDF (the print styles are built in).

## Monthly report (combine)
1. `surfaceo monitor run <url> --format md`: what changed and what was fixed.
2. `surfaceo visibility --client <slug>` and `--history`: the AI visibility trend.
3. GSC/GA4 movement via `search-data-insights`, if connected.
Write a short executive summary first: three wins, three priorities, and what you need from the client. Then the details.

## Proposal / pitch from a cold audit
`surfaceo proposal audit.json --client-name "<Business>" -o proposal.md`, then tailor it. Keep it factual: only issues the audit found, the AI crawler status, and the phased plan. For outreach, lead with one specific, verifiable problem on their site, not the score.
