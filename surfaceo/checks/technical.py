"""Crawlability, indexability, HTTPS, redirects, canonicals, sitemaps, broken links."""
from __future__ import annotations

from collections import defaultdict
from urllib.parse import urlparse

from ..findings import Finding
from ..parse import normalize_url


def _noindex(pd) -> bool:
    return "noindex" in pd.meta_robots or "noindex" in pd.x_robots.lower()


def run(site, **_) -> list[Finding]:
    F: list[Finding] = []
    home = site.pages.get(next(iter(site.pages), ""), None)

    if home is None or home.status == 0 or home.status >= 400:
        F.append(Finding("homepage-unreachable", "technical", "critical", "Homepage could not be fetched",
                         site.start_url, f"status={getattr(home, 'status', 0)}",
                         "Make sure the site resolves, returns 200 and is not blocking normal crawlers."))
        return F

    if site.start_url.startswith("http://") and not (home.final_url or "").startswith("https://"):
        F.append(Finding("no-https", "technical", "critical", "Site is not served over HTTPS", site.start_url,
                         f"final URL {home.final_url}", "Install a TLS certificate and 301 redirect all HTTP URLs to HTTPS."))
    if site.http_redirects_to_https is False:
        F.append(Finding("http-not-redirected", "technical", "high", "HTTP version does not redirect to HTTPS",
                         site.base.replace("https://", "http://"), "", "Add a site-wide 301 redirect from http:// to https://."))
    if (home.final_url or "").startswith("https://") and "strict-transport-security" not in home.headers:
        F.append(Finding("no-hsts", "technical", "low", "HSTS header missing", home.url, "",
                         "Send Strict-Transport-Security: max-age=31536000; includeSubDomains."))

    # robots.txt
    if site.robots_txt is None:
        F.append(Finding("robots-missing", "technical", "medium", "robots.txt not found", site.base + "/robots.txt",
                         f"status={site.robots_status}", "Publish a robots.txt that allows crawling and lists your sitemap.",
                         fixable=False, source="robots"))
    else:
        lines = [l.split("#")[0].strip().lower() for l in site.robots_txt.splitlines()]
        agent, blocks_all = None, False
        for l in lines:
            if l.startswith("user-agent:"):
                agent = l.split(":", 1)[1].strip()
            elif l.replace(" ", "") == "disallow:/" and agent == "*":
                blocks_all = True
        if blocks_all:
            F.append(Finding("robots-blocks-all", "technical", "critical", "robots.txt blocks all crawlers",
                             site.base + "/robots.txt", "User-agent: * / Disallow: /",
                             "Remove the site-wide Disallow unless this is a staging site.", source="robots"))
        if "sitemap:" not in site.robots_txt.lower():
            F.append(Finding("robots-no-sitemap", "technical", "low", "robots.txt does not reference a sitemap",
                             site.base + "/robots.txt", "", "Add 'Sitemap: https://yourdomain/sitemap.xml'.", source="robots"))

    if not site.sitemap_sources:
        F.append(Finding("sitemap-missing", "technical", "high", "No valid XML sitemap found", site.base + "/sitemap.xml",
                         "; ".join(site.sitemap_errors)[:300], "Generate an XML sitemap and submit it in Search Console and Bing Webmaster Tools.",
                         source="sitemap"))
    for e in site.sitemap_errors:
        F.append(Finding("sitemap-error", "technical", "medium", "Sitemap problem", site.base, e,
                         "Fix the sitemap URL or XML so search engines can read it.", source="sitemap"))

    # Sitemap URLs that failed or were noindexed
    sm = {normalize_url(u) for u in site.sitemap_urls}
    for u in sm:
        pd = site.pages.get(u)
        if pd is not None and _noindex(pd):
            F.append(Finding("sitemap-noindex", "technical", "medium", "Noindex page listed in sitemap", u, "",
                             "Remove noindexed URLs from the sitemap or make them indexable.", source="sitemap"))
        r = site.failed.get(u)
        if r is not None and (r.status >= 300 or r.status == 0):
            F.append(Finding("sitemap-bad-url", "technical", "medium", "Sitemap lists a non-200 URL", u,
                             f"status={r.status or r.error}", "Only list final, 200-status canonical URLs in the sitemap.",
                             source="sitemap"))

    # Per-page technical
    for url, pd in site.pages.items():
        if pd.status >= 400:
            F.append(Finding("page-error", "technical", "high", f"Page returns {pd.status}", url))
            continue
        if _noindex(pd):
            sev = "critical" if url == next(iter(site.pages)) else "medium"
            F.append(Finding("noindex", "technical", sev, "Page is set to noindex", url,
                             pd.meta_robots or pd.x_robots, "Remove noindex if this page should appear in search."))
        if len(pd.redirects) > 1:
            chain = " -> ".join(str(s) for s, _ in pd.redirects)
            F.append(Finding("redirect-chain", "technical", "medium", f"Redirect chain of {len(pd.redirects)} hops", url,
                             chain, "Point links and redirects straight to the final URL."))
        if not pd.canonical:
            F.append(Finding("canonical-missing", "technical", "medium", "Canonical tag missing", url, "",
                             "Add <link rel=\"canonical\" href=\"<final URL>\"> to every indexable page.", fixable=True))
        else:
            c = normalize_url(pd.canonical)
            final = normalize_url(pd.final_url or url)
            if c != final:
                target = site.pages.get(c)
                status = target.status if target else site.link_status.get(c)
                if status and status != 200:
                    F.append(Finding("canonical-broken", "technical", "high", "Canonical points to a non-200 URL", url,
                                     f"{pd.canonical} -> {status}", "Point the canonical to a live 200 URL.", fixable=True))
                elif urlparse(c).netloc.removeprefix("www.") != urlparse(final).netloc.removeprefix("www."):
                    F.append(Finding("canonical-cross-domain", "technical", "medium", "Canonical points to another domain", url,
                                     pd.canonical, "Confirm this is intentional (syndication); otherwise self-canonicalise."))
                elif urlparse(c).scheme != urlparse(final).scheme:
                    F.append(Finding("canonical-scheme", "technical", "medium", "Canonical uses a different protocol", url,
                                     pd.canonical, "Use the HTTPS URL in canonical tags.", fixable=True))
        if not pd.lang:
            F.append(Finding("lang-missing", "technical", "low", "<html lang> attribute missing", url, "",
                             "Add lang=\"en\" (or the right language) to the <html> tag.", fixable=True))
        if not pd.viewport:
            F.append(Finding("viewport-missing", "technical", "high", "Mobile viewport meta missing", url, "",
                             "Add <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">.", fixable=True))
        if pd.mixed_content:
            F.append(Finding("mixed-content", "technical", "medium", f"{len(pd.mixed_content)} insecure (http://) resources",
                             url, ", ".join(pd.mixed_content[:3]), "Load every asset over HTTPS."))
        if pd.meta_refresh:
            F.append(Finding("meta-refresh", "technical", "medium", "Meta refresh redirect used", url, "",
                             "Replace meta refresh with a server-side 301."))
        if pd.elapsed > 2.0:
            F.append(Finding("slow-response", "technical", "medium", f"Slow server response ({pd.elapsed}s)", url, "",
                             "Improve hosting, caching or CDN; aim for under 0.8s.", source="crawl"))
        if pd.size > 1_500_000:
            F.append(Finding("heavy-html", "technical", "low", f"Large HTML document ({pd.size // 1024} KB)", url, "",
                             "Reduce inline scripts/styles and page builder bloat."))
        if "content-encoding" not in pd.headers and pd.size > 20_000:
            F.append(Finding("no-compression", "technical", "low", "HTML not compressed (gzip/brotli)", url, "",
                             "Enable gzip or brotli compression on the server."))
        hl = {h["lang"] for h in pd.hreflang}
        if pd.hreflang and "x-default" not in hl:
            F.append(Finding("hreflang-no-default", "technical", "low", "hreflang set without x-default", url, "",
                             "Add an x-default hreflang alternate."))

    # Broken internal links
    broken = defaultdict(list)
    for u, st in site.link_status.items():
        if st == 0 or st >= 400:
            for src, pd in site.pages.items():
                if any(l["href"] == u for l in pd.internal_links):
                    broken[u].append(src)
    for u, srcs in broken.items():
        F.append(Finding("broken-link", "technical", "high", f"Broken internal link ({site.link_status[u] or 'no response'})",
                         u, "Linked from: " + ", ".join(srcs[:3]), "Fix the link target or 301 redirect it."))

    # Duplicate titles / descriptions
    for attr, fid, label in (("title", "duplicate-title", "title"), ("meta_description", "duplicate-description", "meta description")):
        groups = defaultdict(list)
        for u, pd in site.pages.items():
            v = getattr(pd, attr).strip().lower()
            if v and pd.status < 300 and not _noindex(pd):
                groups[v].append(u)
        for v, urls in groups.items():
            if len(urls) > 1:
                F.append(Finding(fid, "onpage", "medium", f"Duplicate {label} on {len(urls)} pages", urls[0],
                                 f"'{v[:80]}' on: " + ", ".join(urls[:4]), f"Write a unique {label} for each page.", fixable=True))
    return F
