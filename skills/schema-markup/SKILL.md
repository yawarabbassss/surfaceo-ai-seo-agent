---
name: schema-markup
description: Detect, validate and generate schema.org JSON-LD with Surfaceo — Organization, LocalBusiness subtypes, WebSite, Article, Product, Service, FAQPage, BreadcrumbList, Person and more. Use for structured data, rich results, entity markup or schema errors.
---

# Structured data

- **Validate a page:** `validate_schema(url)` / `surfaceo schema validate <url>`. This reports JSON parse errors (the whole block is ignored by Google), missing required properties (high) and recommended ones (low).
- **Generate:** `generate_schema(type, data_json)` / `surfaceo schema generate --type Plumber --data facts.json`. It emits only the facts you pass. Ask the user for missing facts rather than inventing them.

## Rules
1. Markup must match visible content. No hidden FAQs, no fake ratings, no self-serving review markup on your own LocalBusiness/Organization.
2. Use the most specific type (Plumber over LocalBusiness, BlogPosting over Article).
3. Use one entity graph. Link nodes with `@id` (e.g. `https://site.com/#org`) so Article.publisher and WebSite.publisher point at the same Organization.
4. Homepage: Organization or LocalBusiness subtype + WebSite. Articles: BlogPosting with author Person (+ url) and dates. Services: Service with provider and areaServed. Deep pages: BreadcrumbList.
5. FAQPage and HowTo rich results are restricted or retired in Google. Keep FAQ markup where real Q&A exists because it still helps machine extraction, but don't promise rich results.
6. After generating, show the JSON-LD, the issues list (should be empty of high), and where it goes (WordPress connector, theme head, or static `<head>`). Offer `seo-fix` to apply it.
