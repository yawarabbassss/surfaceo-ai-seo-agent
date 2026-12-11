"""Titles, meta descriptions, headings, images, internal links, social tags."""
from __future__ import annotations

from ..findings import Finding


def run(site, **_) -> list[Finding]:
    F: list[Finding] = []
    for url, pd in site.pages.items():
        if pd.status >= 300 or not pd.status:
            continue
        t = pd.title
        if not t:
            F.append(Finding("title-missing", "onpage", "high", "Title tag missing", url, "",
                             "Add a unique 50–60 character title with the primary keyword first.", fixable=True))
        elif len(t) < 25:
            F.append(Finding("title-short", "onpage", "low", f"Title too short ({len(t)} chars)", url, t,
                             "Expand to ~50–60 characters including the main keyword and brand.", fixable=True))
        elif len(t) > 65:
            F.append(Finding("title-long", "onpage", "low", f"Title may be truncated ({len(t)} chars)", url, t,
                             "Keep titles under ~60 characters; put the keyword first.", fixable=True))
        if pd.titles_count > 1:
            F.append(Finding("title-multiple", "onpage", "medium", f"{pd.titles_count} <title> tags", url, "",
                             "Keep exactly one <title> in <head> (often a theme + SEO plugin conflict)."))
        d = pd.meta_description
        if not d:
            F.append(Finding("description-missing", "onpage", "medium", "Meta description missing", url, "",
                             "Write a 120–155 character description that answers the searcher's intent.", fixable=True))
        elif len(d) < 70:
            F.append(Finding("description-short", "onpage", "low", f"Meta description short ({len(d)} chars)", url, d,
                             "Expand to 120–155 characters with a clear benefit and call to action.", fixable=True))
        elif len(d) > 165:
            F.append(Finding("description-long", "onpage", "low", f"Meta description long ({len(d)} chars)", url, d[:120] + "…",
                             "Trim to under ~155 characters.", fixable=True))
        if not pd.h1:
            F.append(Finding("h1-missing", "onpage", "medium", "No H1 heading", url, "",
                             "Add one H1 that states the page topic."))
        elif len(pd.h1) > 1:
            F.append(Finding("h1-multiple", "onpage", "low", f"{len(pd.h1)} H1 headings", url, " | ".join(pd.h1[:3]),
                             "Use one H1 and demote the rest to H2."))
        prev = 0
        for lvl, txt in pd.headings:
            if prev and lvl > prev + 1:
                F.append(Finding("heading-skip", "onpage", "low", f"Heading level skips from H{prev} to H{lvl}", url, txt[:80],
                                 "Keep heading levels sequential for clear structure (helps AI extraction too)."))
                break
            prev = lvl
        missing_alt = [i["src"] for i in pd.images if not i["alt"] and not i["decorative"] and i["src"]]
        if missing_alt:
            sev = "medium" if len(missing_alt) >= 3 else "low"
            F.append(Finding("img-alt-missing", "onpage", sev, f"{len(missing_alt)} images missing alt text", url,
                             ", ".join(missing_alt[:3]), "Describe each meaningful image in its alt attribute.", fixable=True))
        if len(pd.internal_links) < 3 and pd.word_count > 150:
            F.append(Finding("few-internal-links", "onpage", "low", f"Only {len(pd.internal_links)} internal links", url, "",
                             "Link to related service/topic pages with descriptive anchors."))
        generic = [l for l in pd.internal_links if l["text"].lower() in ("click here", "read more", "here", "learn more", "more")]
        if len(generic) >= 3:
            F.append(Finding("generic-anchors", "onpage", "low", f"{len(generic)} generic link anchors", url, "",
                             "Use descriptive anchor text that names the destination topic."))
        if not pd.og.get("og:title") or not pd.og.get("og:image"):
            F.append(Finding("og-missing", "onpage", "low", "Open Graph title/image missing", url, "",
                             "Add og:title, og:description and og:image for social and AI previews.", fixable=True))
    return F
