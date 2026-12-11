<div align="center">

# Surfaceo

### The open-source AI SEO agent that **audits, fixes and tracks** your visibility in Google *and* AI search.

SEO · GEO (Generative Engine Optimization) · AEO (Answer Engine Optimization) · Local SEO · Schema · AI visibility tracking

Works in **Claude Code** (plugin), **Claude**, **ChatGPT**, **Cursor**, **Gemini CLI**, **Codex** (MCP), or any agent with a shell (CLI).

[![License: MIT](https://img.shields.io/badge/License-MIT-1DBF73.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-0F3D2E.svg)](pyproject.toml)
[![MCP](https://img.shields.io/badge/MCP-15%20tools-0F3D2E.svg)](docs/clients.md)
[![Tests](https://img.shields.io/badge/accuracy%20suite-passing-1DBF73.svg)](tests/test_accuracy.py)

</div>

---

Most AI SEO tools stop at a report. Surfaceo goes from **finding the problem → writing the fix → applying it to your site → proving it worked**, and it measures whether ChatGPT, Perplexity and Gemini actually mention and cite you.

```text
/surfaceo:audit https://example.com
```

```text
Overall 61/100 (D) · weakest: GEO 38, Schema 52, Local 60
FIX NOW
 [critical] OAI-SearchBot and PerplexityBot blocked in robots.txt → you can't be cited by ChatGPT search or Perplexity
 [critical] Homepage needs JavaScript to render (42 words in raw HTML) → most AI crawlers see an empty page
 [high]     No LocalBusiness schema · phone differs from Google Business Profile (512-555-0199 vs 0100)
QUICK WINS (auto-fixable: 23)  → /surfaceo:fix
```
<sub>Illustrative output format. Your results come only from what Surfaceo measures on your site.</sub>

## Why Surfaceo

| | Typical AI SEO prompt packs | **Surfaceo** |
|---|---|---|
| Findings | Model opinion | **Measured by code**, with evidence on every finding |
| Fixes | "You should…" | **Applies fixes** to WordPress (Yoast/Rank Math aware) and static/Git sites: dry run, diff, backup, rollback |
| AI search | Generic GEO tips | AI crawler access matrix, JS-render check, entity/sameAs, citability, **plus tracking of real AI answers** |
| Your data | n/a | Turns **GSC, GA4, Ahrefs, Semrush** data (MCP or CSV) into ranked opportunities |
| Local SEO | Checklist | NAP consistency vs your GBP, LocalBusiness subtype validation, missing service-area pages |
| Agencies | n/a | White-label HTML/PDF reports, multi-client config, audit → proposal |
| Where it runs | One app | Claude Code plugin + MCP server + CLI: Claude, ChatGPT, Cursor, Gemini CLI, Codex |
| Accuracy | Hope | Fixture **accuracy suite** in CI: every check must catch its planted bug and stay quiet on a clean site |

## Install

**Claude Code (recommended)**
```text
/plugin marketplace add yawarabbassss/surfaceo-ai-seo-agent
/plugin install surfaceo@surfaceo
/surfaceo:setup
```

**Any MCP client / CLI**
```bash
git clone https://github.com/yawarabbassss/surfaceo-ai-seo-agent && cd surfaceo-ai-seo-agent
./install.sh          # macOS/Linux
.\install.ps1         # Windows PowerShell
```
Needs Python 3.10+. See [docs/clients.md](docs/clients.md) for ChatGPT, Claude Desktop, Cursor, Gemini CLI and Codex.

## Commands (Claude Code)

| Command | What it does |
|---|---|
| `/surfaceo:audit <url>` | Full audit: technical, on-page, schema, content/E-E-A-T, GEO, AEO, local (+ `--pagespeed` for Core Web Vitals) |
| `/surfaceo:geo <url>` | AI search readiness + GEO opportunities |
| `/surfaceo:aeo <url>` | Question targets, 40–60 word answer blocks, FAQ schema |
| `/surfaceo:local <url> ...` | NAP vs GBP, LocalBusiness schema, location pages, reviews |
| `/surfaceo:schema validate\|generate` | Validate JSON-LD or generate it from facts (never invents values) |
| `/surfaceo:fix` | Plan → approve → apply fixes to WordPress or static sites, with rollback |
| `/surfaceo:visibility` | Mentions, citations and share of voice in ChatGPT, Perplexity, Gemini |
| `/surfaceo:insights` | Striking-distance keywords, CTR gaps, cannibalization, decay, keyword gaps from GSC/GA4/Ahrefs/Semrush |
| `/surfaceo:monitor <url>` | Re-audit + regression diff (CI-ready) |
| `/surfaceo:report`, `/surfaceo:proposal` | White-label client report, audit-to-proposal |
| `/surfaceo:llms-txt <url>` | Draft an llms.txt |

13 expert skills · 5 specialist agents · 15 MCP tools · 1 WordPress connector plugin.

## CLI quick tour

```bash
surfaceo audit https://example.com --snapshot -o audit.json          # full audit (JSON)
surfaceo audit https://example.com --format html -o report.html      # white-label report → print to PDF
surfaceo audit https://acme.com --local --business-name "Acme Plumbing" --business-phone "+1 512 555 0100" --areas "Austin,Round Rock"
surfaceo robots example.com                                          # which AI crawlers are blocked
surfaceo schema generate --type Plumber --data facts.json
surfaceo perf https://example.com                                    # Core Web Vitals (CrUX + Lighthouse)
surfaceo insights --gsc this-month.csv --gsc-previous last-month.csv --ga4 ga4.csv --competitor rival.csv
surfaceo visibility --brand "Acme Plumbing" --domain acme.com --prompts prompts.txt --competitors "Rival=rival.com"
surfaceo fix plan --audit audit.json && surfaceo fix apply --target wordpress --site https://acme.com   # dry run
surfaceo monitor run https://example.com --fail-on-regression          # use in CI
surfaceo proposal audit.json --client-name "Acme Plumbing"
```

## What it checks

<details><summary><b>Technical SEO</b> — 25+ checks</summary>

HTTPS and HTTP→HTTPS, HSTS, robots.txt (missing, blocks all, no sitemap), XML sitemaps (index files, invalid XML, non-200 and noindex URLs listed), status codes, redirect chains, meta refresh, noindex (meta + X-Robots-Tag), canonicals (missing, broken, cross-domain, protocol), html lang, viewport, mixed content, slow response, HTML weight, compression, hreflang x-default, broken internal links, duplicate titles/descriptions (indexable pages only).
</details>

<details><summary><b>On-page, content & E-E-A-T</b></summary>

Title and description presence and length, multiple titles, H1 and heading hierarchy, image alt text, internal link counts, generic anchors, Open Graph, about/contact/privacy pages, thin content, article author and dates, stale content.
</details>

<details><summary><b>GEO — AI search</b></summary>

AI crawler access matrix separating **search/answer bots** (OAI-SearchBot, ChatGPT-User, PerplexityBot, Claude-SearchBot, Claude-User, Bingbot, Googlebot) from **training bots** (GPTBot, ClaudeBot, Google-Extended, Applebot-Extended, CCBot, meta-externalagent), JavaScript-dependent rendering, entity schema + sameAs, brand summary, answer-first intros, citable facts, outbound sources, llms.txt (honestly marked low priority).
</details>

<details><summary><b>AEO, Schema, Local, Performance</b></summary>

Question headings with/without direct answers, lists/tables, FAQ schema · JSON-LD parse errors, required/recommended properties for 16 types + 30+ LocalBusiness subtypes, entity/WebSite/Breadcrumb coverage, restricted rich-result notes · LocalBusiness schema, NAP consistency vs your GBP, click-to-call, GBP link, map, hours, geo, areaServed, missing service-area pages, reviews · CrUX field LCP/INP/CLS, Lighthouse score and top opportunities.
</details>

## Principles

1. **Evidence or nothing.** Every finding carries a URL and evidence. The skills forbid invented metrics.
2. **Writes need approval.** Fix mode is a dry run until you say `--apply`. Everything is backed up.
3. **Honest about AI search.** Nobody controls AI answers. Surfaceo raises the odds and measures the trend.
4. **Compatible, not locked in.** Bring your own GSC, GA4, Ahrefs, Semrush or DataForSEO via their MCP servers or exports ([docs/integrations.md](docs/integrations.md)).

## Roadmap
- [ ] Bing Webmaster Tools + IndexNow submission
- [ ] Shopify and Webflow fix targets
- [ ] Geo-grid local rank tracking (via DataForSEO MCP)
- [ ] Scheduled AI visibility runs with email digests
- [ ] More languages for content checks

## Contributing
PRs welcome. Every new check needs a planted issue in `tests/fixtures/bad_site` and must stay silent on `good_site`. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Author
Built by **[Yawar Abbas](https://yawarabbas.co)**, a web developer and SEO/GEO/AEO specialist.
[LinkedIn](https://linkedin.com/in/yawar-abbass) · [X @yawarabbassss](https://x.com/yawarabbassss) · [Instagram](https://instagram.com/yawarabbassss)

If Surfaceo saved you time, ⭐ the repo. It helps other people find it.

MIT License.
