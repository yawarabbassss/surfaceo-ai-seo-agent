"""Draft an llms.txt (https://llmstxt.org) from crawled pages. Review before publishing."""
from __future__ import annotations

import re
from urllib.parse import urlparse

SECTIONS = [
    ("Services", re.compile(r"/(services?|solutions?|what-we-do|pricing|plans|products?)(/|$)", re.I)),
    ("Guides & articles", re.compile(r"/(blog|guides?|resources|articles?|insights|learn|docs?)(/|$)", re.I)),
    ("Company", re.compile(r"/(about|team|careers|contact|locations?|reviews|testimonials|case-studies)(/|$)", re.I)),
]


def build(site, name: str = "", summary: str = "") -> str:
    home_url = next(iter(site.pages), site.start_url)
    home = site.pages.get(home_url)
    name = name or (home.og.get("og:site_name") if home else "") or (home.title.split("|")[-1].split("-")[-1].strip() if home and home.title else urlparse(home_url).netloc)
    summary = summary or (home.meta_description if home else "")
    groups: dict[str, list] = {s: [] for s, _ in SECTIONS}
    groups["Other pages"] = []
    for u, pd in site.pages.items():
        if u == home_url or pd.status != 200 or "noindex" in pd.meta_robots:
            continue
        sec = next((s for s, rx in SECTIONS if rx.search(urlparse(u).path)), "Other pages")
        desc = pd.meta_description or pd.first_paragraph[:140]
        groups[sec].append(f"- [{pd.title or u}]({u})" + (f": {desc}" if desc else ""))
    L = [f"# {name}", ""]
    if summary:
        L += [f"> {summary}", ""]
    for sec, items in groups.items():
        if items:
            L += [f"## {sec}", ""] + items[:40] + [""]
    return "\n".join(L).strip() + "\n"
