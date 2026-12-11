"""Run a full audit and return a JSON-serialisable result."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone

from . import __version__
from .checks import ALL
from .crawler import crawl
from .fetch import Fetcher
from .findings import Finding, sort_findings
from .scoring import score

DEFAULT_CHECKS = list(ALL)


class AuditError(RuntimeError):
    """Raised when the site can't be read; the message says why."""


def run_audit(url: str, max_pages: int = 50, checks: list[str] | None = None, pagespeed: bool = False,
              local: bool | None = None, business: dict | None = None, delay: float = 0.0,
              respect_robots: bool = True, site=None) -> dict:
    checks = checks or DEFAULT_CHECKS
    fetcher = Fetcher(delay=delay, respect_robots=respect_robots)
    site = site or crawl(url, max_pages=max_pages, fetcher=fetcher)
    if not any(200 <= pd.status < 300 for pd in site.pages.values()):
        # Never score a site we could not read — every check would be judging an empty page.
        reasons = [f"{u}: {r.error or 'HTTP ' + str(r.status)}" for u, r in list(site.failed.items())[:3]]
        if site.blocked_by_robots:
            reasons.append(f"blocked by robots.txt: {site.blocked_by_robots[0]} (use --ignore-robots on your own site)")
        raise AuditError("Could not fetch any page, so the audit was not scored. " + "; ".join(reasons or ["no response"]))
    findings: list[Finding] = []
    for name in checks:
        fn = ALL.get(name)
        if fn:
            findings.extend(fn(site, local=local, business=business))
    perf = None
    cats_run = list(checks)
    if pagespeed:
        from .performance import findings_from, pagespeed as psi
        home = site.homepage_final or site.start_url
        perf = psi(home)
        findings.extend(findings_from(perf))
        cats_run.append("performance")
    # Local only counts toward the score when the site is a local business (detected or forced).
    from .checks.local import is_local
    if "local" in cats_run and not is_local(site, local, business):
        cats_run.remove("local")
    findings = sort_findings(findings)
    from .checks.geo import ai_crawler_access
    return {
        "tool": "surfaceo", "version": __version__,
        "url": site.start_url, "final_url": site.homepage_final,
        "audited_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "pages_crawled": len(site.pages),
        "fetch_calls": site.fetch_calls,
        "scores": score(findings, cats_run),
        "summary": dict(Counter(f.severity for f in findings)),
        "findings": [f.to_dict() for f in findings],
        "pages": [pd.to_summary() for pd in site.pages.values()],
        "ai_crawlers": ai_crawler_access(site.robots_txt),
        "llms_txt": site.llms_txt is not None,
        "sitemaps": site.sitemap_sources,
        "performance": perf,
    }
