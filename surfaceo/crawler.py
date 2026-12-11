"""Same-host breadth-first crawler seeded from the homepage and the XML sitemap."""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from collections import deque
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlparse

from .fetch import Fetcher, FetchResult
from .parse import PageData, normalize_url, parse_page

SKIP_EXT = re.compile(r"\.(jpg|jpeg|png|gif|webp|svg|pdf|zip|mp4|mp3|webm|css|js|ico|xml|txt|woff2?|ttf|docx?|xlsx?)$", re.I)


@dataclass
class SiteData:
    start_url: str
    base: str = ""
    homepage_final: str = ""
    pages: dict = field(default_factory=dict)  # url -> PageData
    failed: dict = field(default_factory=dict)  # url -> FetchResult (non-HTML or error)
    robots_txt: str | None = None
    robots_status: int = 0
    sitemap_urls: list = field(default_factory=list)
    sitemap_sources: list = field(default_factory=list)
    sitemap_errors: list = field(default_factory=list)
    llms_txt: str | None = None
    blocked_by_robots: list = field(default_factory=list)
    http_redirects_to_https: bool | None = None
    link_status: dict = field(default_factory=dict)  # url -> status for discovered-but-uncrawled links
    fetch_calls: int = 0


def _parse_sitemap(text: str) -> tuple[list[str], list[str]]:
    """Return (page_urls, child_sitemaps)."""
    try:
        root = ET.fromstring(text.encode("utf-8") if isinstance(text, str) else text)
    except ET.ParseError:
        return [], []
    tag = root.tag.split("}")[-1]
    locs = [el.text.strip() for el in root.iter() if el.tag.split("}")[-1] == "loc" and el.text]
    if tag == "sitemapindex":
        return [], locs
    return locs, []


def discover_sitemaps(fetcher: Fetcher, base: str, robots_txt: str | None, site: SiteData, limit: int = 2000) -> None:
    candidates = []
    if robots_txt:
        candidates += [m.strip() for m in re.findall(r"(?im)^\s*sitemap:\s*(\S+)", robots_txt)]
    if not candidates:
        candidates = [urljoin(base, "/sitemap.xml"), urljoin(base, "/sitemap_index.xml")]
    seen = set()
    queue = deque(candidates)
    while queue and len(seen) < 25 and len(site.sitemap_urls) < limit:
        sm = queue.popleft()
        if sm in seen:
            continue
        seen.add(sm)
        r = fetcher.get(sm)
        if not r.ok:
            if sm in candidates and robots_txt and sm in robots_txt:
                site.sitemap_errors.append(f"{sm} declared in robots.txt returned {r.status or r.error}")
            continue
        pages, children = _parse_sitemap(r.text)
        if not pages and not children:
            site.sitemap_errors.append(f"{sm} is not valid sitemap XML")
            continue
        site.sitemap_sources.append(sm)
        site.sitemap_urls.extend(pages[: limit - len(site.sitemap_urls)])
        queue.extend(children)


def crawl(start_url: str, max_pages: int = 50, fetcher: Fetcher | None = None, use_sitemap: bool = True,
          check_links: bool = True, max_link_checks: int = 100) -> SiteData:
    if not re.match(r"^https?://", start_url):
        start_url = "https://" + start_url
    fetcher = fetcher or Fetcher()
    site = SiteData(start_url=start_url)
    p = urlparse(start_url)
    site.base = f"{p.scheme}://{p.netloc}"

    rob = fetcher.get(urljoin(site.base, "/robots.txt"))
    site.robots_status = rob.status
    if rob.ok and "html" not in rob.headers.get("content-type", ""):
        site.robots_txt = rob.text
    llms = fetcher.get(urljoin(site.base, "/llms.txt"))
    if llms.ok and "html" not in llms.headers.get("content-type", "") and llms.text.strip():
        site.llms_txt = llms.text

    if p.scheme == "https":
        h = fetcher.get(f"http://{p.netloc}/")
        if h.final_url:
            site.http_redirects_to_https = h.final_url.startswith("https://")

    if use_sitemap:
        discover_sitemaps(fetcher, site.base, site.robots_txt, site)

    host = p.netloc.lower().removeprefix("www.")
    start = normalize_url(start_url)
    queue = deque([start])
    # Interleave sitemap URLs so important pages are reached even on link-poor sites.
    for u in site.sitemap_urls[: max_pages * 2]:
        queue.append(normalize_url(u))
    seen = {start}
    discovered: dict[str, str] = {}  # link -> first page that linked to it

    while queue and len(site.pages) < max_pages:
        url = queue.popleft()
        if urlparse(url).netloc.lower().removeprefix("www.") != host:
            continue
        if not fetcher.allowed(url):
            site.blocked_by_robots.append(url)
            continue
        r: FetchResult = fetcher.get(url)
        if not r.ok or not r.is_html:
            site.failed[url] = r
            if url == start and not site.pages:
                # Still record the homepage failure as a page so checks can see it.
                site.pages[url] = PageData(url=url, status=r.status, final_url=r.final_url, headers=r.headers)
            continue
        pd = parse_page(url, r.text, r.status, r.headers, r.final_url, r.elapsed, r.size, r.redirects)
        site.pages[url] = pd
        if url == start:
            site.homepage_final = r.final_url
            # If the homepage redirected to another host (e.g. www), follow that host.
            nh = urlparse(r.final_url).netloc.lower().removeprefix("www.")
            host = nh or host
        for link in pd.internal_links:
            href = link["href"]
            discovered.setdefault(href, url)
            if href not in seen and not SKIP_EXT.search(urlparse(href).path):
                seen.add(href)
                queue.append(href)

    if check_links:
        crawled = set(site.pages) | set(site.failed)
        todo = [u for u in discovered if u not in crawled][:max_link_checks]
        for u in todo:
            site.link_status[u] = fetcher.head_status(u)
        for u, r in site.failed.items():
            site.link_status[u] = r.status
    site.fetch_calls = fetcher.calls
    return site


def linked_from(site: SiteData, target: str) -> list[str]:
    return [u for u, pd in site.pages.items() if any(l["href"] == target for l in pd.internal_links)]
