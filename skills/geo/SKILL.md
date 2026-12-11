---
name: geo
description: Generative Engine Optimization with Surfaceo — make a site retrievable, understandable and citable by ChatGPT search, Perplexity, Gemini, Google AI Overviews/AI Mode, Claude and Copilot. Use for "get cited by AI", "show up in ChatGPT", AI Overviews, llms.txt, AI crawlers, entity optimisation or GEO opportunities.
---

# GEO — getting cited by AI engines

AI answers are built in three steps: **retrieve** (crawl/search index), **understand** (entities, structure) and **select & cite** (trust, specificity, answer fit). Work through them in that order.

## 1. Retrieve — can they reach you?
- `ai_crawler_access(url)` / `surfaceo robots <url>`. Search/answer bots (OAI-SearchBot, ChatGPT-User, PerplexityBot, Claude-SearchBot, Bingbot, Googlebot) must be allowed. Training bots (GPTBot, ClaudeBot, Google-Extended, CCBot) are the owner's choice.
- Check CDN/WAF bot blocking too. Cloudflare's AI-bot blocking can override robots.txt, so ask the user to check that dashboard.
- `js-dependent` is critical: most AI crawlers don't run JavaScript. The fix is SSR/SSG.
- Bing matters: ChatGPT search and Copilot lean on Bing's index. Recommend Bing Webmaster Tools + IndexNow.
- llms.txt: optional, low priority (`draft_llms_txt` / `surfaceo llms-txt`). Be honest that adoption is unconfirmed.

## 2. Understand — are you a clear entity?
- Organization/LocalBusiness schema on the homepage with `sameAs` links (LinkedIn, GBP, Crunchbase, Wikidata, socials). See `schema-markup`.
- Consistent name, description and category across the site, GBP, directories and social bios.
- A plain brand summary near the top of the homepage: who you are, what you do, for whom, where.

## 3. Get selected & cited
- Answer-first: open key pages with a 40–60 word direct answer (`no-answer-first`).
- Specific, checkable facts: numbers, prices, dates, named methods, original data (`few-citable-facts`). Cite sources (`no-outbound-sources`).
- Visible authorship and freshness (`no-author`, `no-date`, `stale-content`).
- Comparison, "best X for Y", pricing and how-to pages match how people prompt AI.
- Third-party presence: AI engines lean heavily on review sites, Reddit, YouTube, industry lists and news. Use `top_cited_sources` from `ai-visibility` to find which domains engines trust for this niche, then target them (PR, listings, reviews, community answers).

## GEO opportunity report
1. Run `seo-audit` with GEO checks.
2. If keys exist, run `ai-visibility` with 10–30 real buyer prompts.
3. Report: crawler access, entity gaps, the **prompts where competitors appear and the user doesn't**, the sources cited for those prompts, and page-level content changes, ranked by effort vs. impact.

Never promise inclusion in AI answers. Frame everything as raising the odds, and re-measure monthly.
