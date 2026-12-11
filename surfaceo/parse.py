"""Extract SEO, GEO, AEO and local signals from one HTML page."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from urllib.parse import urldefrag, urljoin, urlparse

from bs4 import BeautifulSoup

PHONE_RE = re.compile(r"(?:\+?1[\s.-]?)?\(?\b\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}\b|\+\d{1,3}[\s.-]?\d{2,4}[\s.-]?\d{3,4}[\s.-]?\d{3,4}")
QUESTION_RE = re.compile(r"^(what|why|how|when|where|who|which|can|do|does|is|are|should|will|could)\b|\?$", re.I)
NUMBER_FACT_RE = re.compile(r"\b\d+(?:[.,]\d+)?\s?(?:%|percent|x|times|million|billion|k\b|years?|hours?|days?|minutes?|\$)|\$\s?\d")
GBP_RE = re.compile(r"(g\.page/|maps\.app\.goo\.gl/|google\.[a-z.]+/maps|maps\.google\.[a-z.]+|goo\.gl/maps|"
                    r"business\.google\.com|g\.co/kgs|search\.google\.com/local)", re.I)


def normalize_url(url: str) -> str:
    url, _ = urldefrag(url)
    p = urlparse(url)
    path = p.path or "/"
    return p._replace(scheme=p.scheme.lower(), netloc=p.netloc.lower(), path=path).geturl()


def _walk_jsonld(obj, out: list) -> None:
    if isinstance(obj, list):
        for o in obj:
            _walk_jsonld(o, out)
    elif isinstance(obj, dict):
        if "@graph" in obj:
            _walk_jsonld(obj["@graph"], out)
        if "@type" in obj:
            out.append(obj)


@dataclass
class PageData:
    url: str
    status: int = 0
    final_url: str = ""
    elapsed: float = 0.0
    size: int = 0
    headers: dict = field(default_factory=dict)
    redirects: list = field(default_factory=list)
    title: str = ""
    titles_count: int = 0
    meta_description: str = ""
    meta_robots: str = ""
    x_robots: str = ""
    canonical: str = ""
    lang: str = ""
    viewport: bool = False
    charset: bool = False
    h1: list = field(default_factory=list)
    headings: list = field(default_factory=list)  # [(level, text)]
    word_count: int = 0
    first_paragraph: str = ""
    images: list = field(default_factory=list)  # [{src, alt}]
    internal_links: list = field(default_factory=list)  # [{href, text, nofollow}]
    external_links: list = field(default_factory=list)
    jsonld: list = field(default_factory=list)
    jsonld_errors: list = field(default_factory=list)
    microdata: bool = False
    og: dict = field(default_factory=dict)
    twitter: dict = field(default_factory=dict)
    hreflang: list = field(default_factory=list)
    lists: int = 0
    tables: int = 0
    question_headings: list = field(default_factory=list)
    answer_after_question: int = 0
    phones: list = field(default_factory=list)
    tel_links: list = field(default_factory=list)
    address_text: str = ""
    map_embed: bool = False
    gbp_links: list = field(default_factory=list)
    author: str = ""
    published: str = ""
    modified: str = ""
    number_facts: int = 0
    scripts: int = 0
    mixed_content: list = field(default_factory=list)
    meta_refresh: bool = False
    text_sample: str = ""

    @property
    def types(self) -> list[str]:
        out = []
        for o in self.jsonld:
            t = o.get("@type")
            out.extend(t if isinstance(t, list) else [t])
        return [str(t) for t in out if t]

    def to_summary(self) -> dict:
        return {
            "url": self.url, "status": self.status, "title": self.title,
            "meta_description": self.meta_description, "h1": self.h1[:3],
            "word_count": self.word_count, "canonical": self.canonical,
            "schema_types": self.types, "internal_links": len(self.internal_links),
            "images": len(self.images),
            "images_missing_alt": sum(1 for i in self.images if not i["alt"]),
        }


def parse_page(url: str, html: str, status: int = 200, headers: dict | None = None, final_url: str = "",
               elapsed: float = 0.0, size: int = 0, redirects: list | None = None) -> PageData:
    headers = headers or {}
    base = final_url or url
    pd = PageData(url=url, status=status, final_url=base, elapsed=elapsed, size=size or len(html),
                  headers=headers, redirects=redirects or [])
    pd.x_robots = headers.get("x-robots-tag", "")
    soup = BeautifulSoup(html, "html.parser")

    # JSON-LD before stripping scripts
    for s in soup.find_all("script", attrs={"type": re.compile("ld\\+json", re.I)}):
        raw = (s.string or s.get_text() or "").strip()
        if not raw:
            continue
        try:
            _walk_jsonld(json.loads(raw), pd.jsonld)
        except json.JSONDecodeError as e:
            pd.jsonld_errors.append(f"Invalid JSON-LD: {e.msg} (line {e.lineno})")
    pd.microdata = bool(soup.find(attrs={"itemscope": True}))
    pd.scripts = len(soup.find_all("script", src=True))

    titles = soup.find_all("title")
    pd.titles_count = len(titles)
    pd.title = titles[0].get_text(" ", strip=True) if titles else ""
    html_tag = soup.find("html")
    pd.lang = (html_tag.get("lang") or "").strip() if html_tag else ""

    for m in soup.find_all("meta"):
        name = (m.get("name") or "").lower()
        prop = (m.get("property") or "").lower()
        content = (m.get("content") or "").strip()
        if name == "description" and not pd.meta_description:
            pd.meta_description = content
        elif name == "robots":
            pd.meta_robots = content.lower()
        elif name == "viewport":
            pd.viewport = True
        elif name == "author" and not pd.author:
            pd.author = content
        elif name.startswith("twitter:"):
            pd.twitter[name] = content
        if prop.startswith("og:"):
            pd.og[prop] = content
        if prop == "article:published_time":
            pd.published = content
        if prop == "article:modified_time":
            pd.modified = content
        if m.get("charset") or (m.get("http-equiv") or "").lower() == "content-type":
            pd.charset = True
        if (m.get("http-equiv") or "").lower() == "refresh":
            pd.meta_refresh = True

    for link in soup.find_all("link"):
        rel = [r.lower() for r in (link.get("rel") or [])]
        href = link.get("href") or ""
        if "canonical" in rel and href and not pd.canonical:
            pd.canonical = urljoin(base, href)
        if "alternate" in rel and link.get("hreflang"):
            pd.hreflang.append({"lang": link.get("hreflang"), "href": urljoin(base, href)})
        if "author" in rel and not pd.author:
            pd.author = href

    # Mixed content (only meaningful on https pages)
    if base.startswith("https://"):
        for tag, attr in (("img", "src"), ("script", "src"), ("link", "href"), ("iframe", "src")):
            for el in soup.find_all(tag):
                v = el.get(attr) or ""
                if v.startswith("http://"):
                    pd.mixed_content.append(v)

    for el in soup.find_all("iframe"):
        src = el.get("src") or ""
        if "google.com/maps" in src or "maps.google" in src:
            pd.map_embed = True

    # Author / date heuristics from markup
    if not pd.author:
        a = soup.find(attrs={"class": re.compile(r"\b(author|byline)\b", re.I)}) or soup.find(attrs={"rel": "author"})
        if a:
            pd.author = a.get_text(" ", strip=True)[:120]
    if not pd.published:
        t = soup.find("time", datetime=True)
        if t:
            pd.published = t["datetime"]
    for o in pd.jsonld:
        if not pd.published and o.get("datePublished"):
            pd.published = str(o["datePublished"])
        if not pd.modified and o.get("dateModified"):
            pd.modified = str(o["dateModified"])
        if not pd.author and o.get("author"):
            au = o["author"]
            if isinstance(au, list) and au:
                au = au[0]
            pd.author = au.get("name", "") if isinstance(au, dict) else str(au)

    addr = soup.find("address")
    if addr:
        pd.address_text = addr.get_text(" ", strip=True)[:300]

    host = urlparse(base).netloc.lower().removeprefix("www.")
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if href.startswith("tel:"):
            pd.tel_links.append(re.sub(r"[^\d+]", "", href[4:]))
            continue
        if href.startswith(("mailto:", "javascript:", "#", "data:")):
            continue
        absu = normalize_url(urljoin(base, href))
        if GBP_RE.search(absu):
            pd.gbp_links.append(absu)
        rel = [r.lower() for r in (a.get("rel") or [])]
        item = {"href": absu, "text": a.get_text(" ", strip=True)[:100], "nofollow": "nofollow" in rel}
        lh = urlparse(absu).netloc.lower().removeprefix("www.")
        if urlparse(absu).scheme not in ("http", "https"):
            continue
        (pd.internal_links if lh == host else pd.external_links).append(item)

    for img in soup.find_all("img"):
        src = img.get("src") or img.get("data-src") or ""
        alt = img.get("alt")
        pd.images.append({"src": urljoin(base, src) if src else "", "alt": (alt or "").strip(),
                          "decorative": alt == "" and img.get("role") == "presentation"})

    # Body text analysis
    body = soup.find("body") or soup
    for t in body.find_all(["script", "style", "noscript", "template", "svg"]):
        t.decompose()
    for h in body.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
        txt = h.get_text(" ", strip=True)
        lvl = int(h.name[1])
        pd.headings.append((lvl, txt))
        if lvl == 1:
            pd.h1.append(txt)
        if lvl in (2, 3) and QUESTION_RE.search(txt):
            pd.question_headings.append(txt)
            nxt = h.find_next(["p", "ul", "ol", "table", "h1", "h2", "h3", "h4"])
            if nxt is not None and nxt.name in ("p", "ul", "ol", "table"):
                words = len(nxt.get_text(" ", strip=True).split())
                if nxt.name != "p" or 15 <= words <= 80:
                    pd.answer_after_question += 1
    pd.lists = len(body.find_all(["ul", "ol"]))
    pd.tables = len(body.find_all("table"))
    for p in body.find_all("p"):
        txt = p.get_text(" ", strip=True)
        if len(txt.split()) >= 12:
            pd.first_paragraph = txt[:600]
            break
    text = body.get_text(" ", strip=True)
    text = re.sub(r"\s+", " ", text)
    pd.word_count = len(text.split())
    pd.text_sample = text[:2000]
    pd.number_facts = len(NUMBER_FACT_RE.findall(text))
    phones = {re.sub(r"[^\d+]", "", m) for m in PHONE_RE.findall(text)}
    pd.phones = sorted(p for p in phones if 10 <= len(p.lstrip("+")) <= 15)
    return pd
