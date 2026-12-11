---
name: technical-seo
description: Diagnose and fix crawlability, indexability, HTTPS, redirects, canonicals, robots.txt, XML sitemaps, hreflang, broken links, mixed content and Core Web Vitals with Surfaceo. Use for indexing problems, "pages not indexed", migrations, speed/CWV questions or technical checks.
---

# Technical SEO

Run `surfaceo audit <url> --checks technical,onpage --pagespeed -o audit.json`, or the MCP `audit_site(..., checks="technical,onpage", pagespeed=True)`. For one URL use `audit_page` / `surfaceo page <url>`; for CWV only use `core_web_vitals` / `surfaceo perf <url>`.

## Triage order
1. Reachability: homepage status, HTTPS + HTTP→HTTPS redirect, `robots-blocks-all`.
2. Indexability: `noindex` (meta or X-Robots-Tag), canonicals (`canonical-broken`, cross-domain, scheme), sitemap health (`sitemap-missing`, `sitemap-noindex`, `sitemap-bad-url`).
3. Link graph: `broken-link`, `redirect-chain`, `few-internal-links`.
4. Rendering & speed: `js-dependent` (also kills AI crawlers), `slow-response`, CWV field data (LCP ≤ 2.5s, INP ≤ 200ms, CLS ≤ 0.1 at p75).
5. Hygiene: lang, viewport, HSTS, compression, mixed content, hreflang x-default.

## Fix guidance
- Give the exact fix for the stack you detect. WordPress: name the setting or plugin screen. Nginx/Apache/Cloudflare/Vercel/Next.js: give the config snippet.
- Canonicals: self-referencing, absolute, HTTPS, final 200 URL. Never canonicalise paginated pages to page 1.
- Sitemaps: only indexable 200 canonical URLs. Reference the sitemap in robots.txt and submit it in GSC and Bing Webmaster Tools.
- CWV: prioritise from PageSpeed `opportunities` by savings. Field (CrUX) data beats lab data. If there's no field data, say so.
- If GSC tools are connected, confirm indexing with URL Inspection before calling something "not indexed".
