---
name: ai-visibility
description: Track whether a brand is mentioned and cited in ChatGPT (OpenAI), Perplexity and Gemini answers for real buyer prompts, measure share of voice against competitors, and see which sources AI engines cite. Use for "am I showing up in ChatGPT/AI", AI share of voice, GEO measurement or monthly AI visibility reports.
---

# AI visibility tracking

## Setup
API keys in the environment, any subset: `OPENAI_API_KEY`, `PERPLEXITY_API_KEY`, `GEMINI_API_KEY`. Models can be overridden with `SURFACEO_OPENAI_MODEL` etc. Each prompt × engine is one paid API call, capped by `--max-calls` (default 60 from config).

## Build the prompt set (the most important step)
- 10–30 prompts a real buyer would type, mixing: category ("best <service> in <city>"), problem ("how do I fix <problem>"), comparison ("<brand> vs <competitor>"), and brand ("is <brand> legit", "<brand> pricing").
- Use the customer's own words: GSC question queries, sales calls, reviews. Keep the set **fixed** between runs so trends mean something.
- Save to `prompts.txt` (one per line) or a client in `surfaceo.config.json`.

## Run
`surfaceo visibility --brand "Acme Plumbing" --domain acmeplumbing.com --prompts prompts.txt --competitors "Rival=rival.com,Other=other.com"`
(MCP: `track_ai_visibility(brand, domain, prompts, competitors_json)`). History: `surfaceo visibility --brand "Acme Plumbing" --history`.

## Report
- Mention rate and citation rate overall and per engine, plus share of voice vs competitors.
- **Prompts where you're missing** (`prompts_missing_you`): this is the action list.
- `top_cited_sources`: the domains engines trust in this niche. Target them (listings, reviews, PR, community answers).
- Change vs the previous run (`change_vs_previous`): newly won and newly lost prompts.

## Caveats to state
AI answers vary run to run and by user location and personalisation. API answers can differ from the consumer apps. Treat one run as a sample and look at trends across runs. Never present a single run as definitive.
