---
name: seo-audit
description: Run a full Surfaceo website audit (technical SEO, on-page, schema, content/E-E-A-T, GEO, AEO, local SEO, optional Core Web Vitals) and turn it into a prioritised action plan. Use for "audit my site", "why am I not ranking", "SEO health check", or any site review.
---

# Full audit workflow

1. **Scope.** Get the URL. Ask only if unclear: is it a local business (and its GBP name, phone, service areas)? Do they want Core Web Vitals (adds ~30–60s)?
2. **Run.**
   - MCP: `audit_site(url, max_pages=50, pagespeed=<bool>, local=<bool>, business_name, business_phone, service_areas)`
   - CLI: `surfaceo audit <url> --max-pages 50 --snapshot --summary` (+ `--pagespeed`, `--local --business-name ... --business-phone ... --areas "A,B"`)
   - Save the full result for later steps: `surfaceo audit <url> -o audit.json --snapshot`
3. **Drill in.** Use `get_findings(category=..., severity=...)` or read `audit.json`. Group the same issue across URLs.
4. **Write the answer** in this shape:
   - **Score line:** overall score and grade, plus the 2–3 weakest categories.
   - **Fix now:** critical and high items, each with evidence, affected URLs (count + examples) and the concrete fix.
   - **Quick wins:** fixable medium/low items. Offer `seo-fix` to apply them.
   - **AI search readiness:** AI crawler access table, JS-rendering risk, entity schema, answer-first content.
   - **Next 30 days:** 3–5 actions in order.
5. **Offer the next step:** apply quick wins (`seo-fix`), a client report (`agency-reports`), AI visibility tracking, or a GSC/GA4 data pass (`search-data-insights`) if those tools are connected.

## Interpreting results

- `no-https` / `robots-blocks-all` / `noindex` on the homepage / `js-dependent` always lead the report.
- `ai-training-bot-blocked` is **info**: a business choice, not an error. Explain the trade-off; don't push unblocking.
- `llms-txt-missing` is low priority. Say plainly that major AI engines haven't confirmed using llms.txt.
- FAQ/HowTo `schema-limited` notes: Google limits these rich results, but the markup still helps machines parse Q&A.
- Pages crawled is a sample (default 50). For big sites, say so and offer a bigger crawl (`--max-pages 200`).
- The score is a prioritisation aid, not a ranking predictor. Don't promise ranking changes from score changes.
