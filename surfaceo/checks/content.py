"""Content quality and E-E-A-T trust signals."""
from __future__ import annotations

import re
from datetime import datetime, timezone

from ..findings import Finding

TRUST_PAGES = {
    "about": re.compile(r"/(about|about-us|who-we-are|our-story|company)(/|$)", re.I),
    "contact": re.compile(r"/(contact|contact-us|get-in-touch)(/|$)", re.I),
    "privacy": re.compile(r"/(privacy|privacy-policy)(/|$)", re.I),
}
ARTICLE_PATH = re.compile(r"/(blog|news|articles?|insights|resources|guides?|posts?)/.+", re.I)


def _parse_date(s: str):
    s = (s or "").strip().replace("Z", "+00:00")
    for cand in (s, s[:19], s[:10]):
        try:
            d = datetime.fromisoformat(cand)
            return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def run(site, **_) -> list[Finding]:
    F: list[Finding] = []
    all_links = set(site.pages)
    for pd in site.pages.values():
        all_links.update(l["href"] for l in pd.internal_links)
    for name, rx in TRUST_PAGES.items():
        if not any(rx.search(u) for u in all_links):
            sev = "medium" if name in ("about", "contact") else "low"
            F.append(Finding(f"no-{name}-page", "content", sev, f"No {name} page found", site.base, "",
                             f"Publish and link a clear {name} page — a core trust signal for Google and AI engines."))
    home = next(iter(site.pages), None)
    now = datetime.now(timezone.utc)
    for url, pd in site.pages.items():
        if pd.status >= 300 or not pd.status:
            continue
        is_article = bool(ARTICLE_PATH.search(url)) or any(t in ("Article", "BlogPosting", "NewsArticle") for t in pd.types)
        if url != home and pd.word_count < 250:
            F.append(Finding("thin-content", "content", "medium" if is_article else "low",
                             f"Thin content ({pd.word_count} words)", url, "",
                             "Expand with original, specific information, or merge/noindex if the page has no search purpose."))
        if is_article:
            if not pd.author:
                F.append(Finding("no-author", "content", "medium", "Article has no visible author", url, "",
                                 "Add an author byline linked to a bio page, plus Person schema."))
            if not pd.published and not pd.modified:
                F.append(Finding("no-date", "content", "medium", "Article has no publish/updated date", url, "",
                                 "Show a published and last-updated date and mark them up in Article schema."))
            else:
                d = _parse_date(pd.modified or pd.published)
                if d and (now - d).days > 540:
                    F.append(Finding("stale-content", "content", "low", f"Content last dated {d.date()}", url, "",
                                     "Refresh facts and examples; AI engines prefer recently updated sources."))
    return F
