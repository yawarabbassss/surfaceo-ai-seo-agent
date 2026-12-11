"""Agency mode: turn an audit into a client proposal. Prices and timelines come from your config, never invented."""
from __future__ import annotations

from .report import CAT_LABEL, action_plan


def build(audit: dict, branding: dict, client_name: str = "", packages: list[dict] | None = None) -> str:
    s = audit["scores"]
    ap = action_plan(audit)
    weakest = sorted(s["categories"].items(), key=lambda kv: kv[1])[:3]
    who = client_name or audit["url"]
    L = [f"# SEO & AI search growth proposal for {who}", "",
         f"Prepared by {branding.get('agency_name', '')}" + (f" · {branding['website']}" if branding.get("website") else ""), "",
         "## Where you stand today", "",
         f"We audited {audit['pages_crawled']} pages of {audit['url']} on {audit['audited_at'][:10]}. "
         f"Overall score: **{s['overall']}/100**. The weakest areas are "
         + ", ".join(f"{CAT_LABEL[c]} ({v})" for c, v in weakest) + ".", ""]
    if ap["fix_now"]:
        L += ["## Problems costing you visibility now", ""]
        for r in ap["fix_now"][:8]:
            L.append(f"- **{r['title']}** ({len(r['urls']) or 1} URL{'s' if len(r['urls']) != 1 else ''}) — {r['fix']}")
        L.append("")
    ai = audit.get("ai_crawlers") or {}
    blocked = [b for b, i in ai.items() if i["blocked"] and i["kind"] == "search"]
    L += ["## AI search readiness (ChatGPT, Perplexity, Gemini, AI Overviews)", "",
          ("AI search crawlers currently blocked: " + ", ".join(blocked) + ". These must be unblocked before AI engines can cite you.")
          if blocked else "AI search crawlers can reach the site. The work is making pages easy to extract, trust and cite.", ""]
    L += ["## Plan", "",
          "**Phase 1 — Fix the foundations:** resolve every critical and high issue above, "
          f"plus {len(ap['quick_wins'])} quick wins we can apply directly.",
          "**Phase 2 — Win answers:** entity schema, answer-first content, FAQs built from your real search queries, "
          "and local signals where relevant.",
          "**Phase 3 — Grow and measure:** monthly AI visibility tracking, Search Console opportunity reports, "
          "and content for keyword gaps.", ""]
    if packages:
        L += ["## Investment", "", "| Package | Includes | Price |", "|---|---|---|"]
        for p in packages:
            L.append(f"| {p.get('name','')} | {p.get('includes','')} | {p.get('price','')} |")
        L.append("")
    else:
        L += ["## Investment", "", "_Add your packages under `proposal.packages` in surfaceo.config.json._", ""]
    L += ["## Next step", "", f"Reply to approve Phase 1 and we will confirm a start date."
          + (f" Contact: {branding['contact_email']}" if branding.get("contact_email") else "")]
    return "\n".join(L)
