---
name: local-seo
description: Local SEO with Surfaceo for service-area and storefront businesses — NAP consistency, LocalBusiness schema, Google Business Profile alignment, location/service-area pages, reviews, map signals and local AI answers. Use for Google Maps, local pack, "near me", GBP, citations, multi-location or service-area questions.
---

# Local SEO

## Inputs to collect (one short question if missing)
The exact GBP business name, primary phone, address (or "service-area business"), the cities served, the primary GBP category and the top 3 local competitors.

## Run
`surfaceo audit <url> --local --business-name "<GBP name>" --business-phone "<phone>" --areas "City A,City B" -o audit.json`
(MCP: `audit_site(url, local=True, business_name=..., business_phone=..., service_areas="A,B")`)

## Read the findings
- `nap-phone-mismatch`, `nap-name-mismatch`, `nap-multiple-phones`: one canonical NAP everywhere (site, schema, GBP, citations).
- `no-localbusiness-schema` and `local-no-*`: generate the most specific subtype (Plumber, Dentist, Attorney, HVACBusiness…) with `generate_schema` using **only facts the user confirmed**.
- `missing-location-pages`: one genuinely useful page per served city, with local projects, photos, reviews from that area, local FAQs, and directions or areas covered. Never spin doorway pages that just swap the city name.
- `no-gbp-link`, `no-map-embed`, `no-click-to-call`, `no-reviews-shown`: conversion and trust basics.

## Beyond the website (give as a checklist; Surfaceo can't read GBP)
- GBP: primary category, secondary categories, services, hours, photos, products, Q&A, regular posts, review replies. Draft review replies on request.
- Citations: consistent NAP on the top directories for the country and niche (for the US: Apple Business Connect, Bing Places, Yelp, BBB, Angi/Thumbtack/Houzz by niche, Nextdoor).
- Reviews: a steady review request process. Never gate or fake reviews. Don't mark up your own reviews with schema on your own business page.
- Local AI answers: run `ai-visibility` with prompts like "best <service> in <city>" and "<service> near <landmark> open now".
- Rank grids/geo-grid tracking need a data source (e.g. DataForSEO or Local Falcon via MCP). Use it if connected; otherwise say it isn't measured.
