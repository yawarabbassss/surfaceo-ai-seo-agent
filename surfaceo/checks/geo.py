"""Generative Engine Optimization: can AI engines reach, understand, trust and cite this site?"""
from __future__ import annotations

from ..findings import Finding

# Crawlers that fetch pages for AI *search answers/citations* — blocking these removes you from answers.
AI_SEARCH_BOTS = {
    "OAI-SearchBot": "ChatGPT search",
    "ChatGPT-User": "ChatGPT browsing on user request",
    "PerplexityBot": "Perplexity",
    "Claude-SearchBot": "Claude search",
    "Claude-User": "Claude browsing on user request",
    "Bingbot": "Bing & Copilot (also feeds ChatGPT search)",
    "Googlebot": "Google Search & AI Overviews",
}
# Crawlers used mainly for model training — blocking is a business choice, not an error.
AI_TRAINING_BOTS = {
    "GPTBot": "OpenAI training",
    "ClaudeBot": "Anthropic training",
    "Google-Extended": "Gemini training/grounding opt-out token",
    "Applebot-Extended": "Apple Intelligence training",
    "CCBot": "Common Crawl (used by many LLMs)",
    "meta-externalagent": "Meta AI",
}


def robots_groups(robots_txt: str) -> dict[str, list[tuple[str, str]]]:
    """Parse robots.txt into {agent_lower: [(directive, path)]}, handling grouped user-agents."""
    groups: dict[str, list[tuple[str, str]]] = {}
    current: list[str] = []
    last_was_agent = False
    for raw in robots_txt.splitlines():
        line = raw.split("#")[0].strip()
        if ":" not in line:
            continue
        k, v = [x.strip() for x in line.split(":", 1)]
        k = k.lower()
        if k == "user-agent":
            if not last_was_agent:
                current = []
            current.append(v.lower())
            groups.setdefault(v.lower(), [])
            last_was_agent = True
        elif k in ("allow", "disallow"):
            for a in current:
                groups[a].append((k, v))
            last_was_agent = False
        else:
            last_was_agent = False
    return groups


def bot_blocked_root(groups: dict, bot: str) -> bool:
    rules = groups.get(bot.lower())
    if rules is None:
        rules = groups.get("*", [])
    disallow_root = any(d == "disallow" and p == "/" for d, p in rules)
    allow_root = any(d == "allow" and p == "/" for d, p in rules)
    return disallow_root and not allow_root


def ai_crawler_access(robots_txt: str | None) -> dict[str, dict]:
    out = {}
    groups = robots_groups(robots_txt or "")
    for bot, purpose in {**AI_SEARCH_BOTS, **AI_TRAINING_BOTS}.items():
        out[bot] = {"purpose": purpose, "blocked": bot_blocked_root(groups, bot),
                    "kind": "search" if bot in AI_SEARCH_BOTS else "training"}
    return out


def run(site, **_) -> list[Finding]:
    F: list[Finding] = []
    home_url = next(iter(site.pages), None)
    access = ai_crawler_access(site.robots_txt)
    for bot, info in access.items():
        if not info["blocked"]:
            continue
        if info["kind"] == "search":
            F.append(Finding("ai-search-bot-blocked", "geo", "critical" if bot in ("Googlebot", "Bingbot") else "high",
                             f"{bot} is blocked in robots.txt", site.base + "/robots.txt",
                             f"Blocks {info['purpose']}", f"Allow {bot} so your pages can be fetched and cited.", source="robots"))
        else:
            F.append(Finding("ai-training-bot-blocked", "geo", "info", f"{bot} is blocked in robots.txt",
                             site.base + "/robots.txt", f"Opts out of {info['purpose']}",
                             "A valid business choice. It does not stop AI search citations, but less presence in training data "
                             "can reduce how often models know your brand.", source="robots"))

    if site.llms_txt is None:
        F.append(Finding("llms-txt-missing", "geo", "low", "No /llms.txt file", site.base + "/llms.txt", "",
                         "Optional: publish llms.txt summarising your key pages (`surfaceo llms-txt` can draft it). "
                         "Adoption by major AI engines is unconfirmed, so treat it as low priority.", fixable=True))

    if home_url and home_url in site.pages:
        home = site.pages[home_url]
        # JS-rendered sites: most AI crawlers do not execute JavaScript.
        if home.status == 200 and home.word_count < 80 and home.scripts >= 3:
            F.append(Finding("js-dependent", "geo", "critical", "Homepage content appears to need JavaScript to render",
                             home_url, f"{home.word_count} words in raw HTML, {home.scripts} external scripts",
                             "Serve content as server-rendered or static HTML. GPTBot, ClaudeBot and PerplexityBot generally do not run JavaScript."))
        org = [o for o in home.jsonld if str(o.get("@type")) in ("Organization", "LocalBusiness", "Corporation")
               or "Organization" in str(o.get("@type"))]
        if org and not any(o.get("sameAs") for o in org):
            F.append(Finding("no-sameas", "geo", "medium", "Entity schema has no sameAs profiles", home_url, "",
                             "List your LinkedIn, Google Business Profile, Crunchbase, Wikipedia/Wikidata and social URLs in sameAs "
                             "so engines can connect your brand entity.", fixable=True, source="schema"))
        if home.status == 200 and not home.meta_description and not home.first_paragraph:
            F.append(Finding("no-brand-summary", "geo", "medium", "No clear brand summary on the homepage", home_url, "",
                             "Add a plain 1–2 sentence statement near the top: who you are, what you do, for whom, where."))

    for url, pd in site.pages.items():
        if pd.status != 200 or pd.word_count < 300:
            continue
        fp = pd.first_paragraph
        if fp and len(fp.split()) > 90:
            F.append(Finding("no-answer-first", "geo", "low", "Intro buries the answer", url, fp[:140] + "…",
                             "Open with a 40–60 word direct answer/summary; AI engines extract the first clear statement."))
        if pd.word_count > 600 and pd.number_facts < 2:
            F.append(Finding("few-citable-facts", "geo", "low", "Few specific facts or figures", url, "",
                             "Add concrete, sourced numbers, dates, prices or results — specific claims get cited more."))
        ext = [l for l in pd.external_links if not l["nofollow"]]
        if pd.word_count > 800 and not ext:
            F.append(Finding("no-outbound-sources", "geo", "low", "Long page cites no external sources", url, "",
                             "Link to authoritative sources for key claims to support trust."))
    return F
