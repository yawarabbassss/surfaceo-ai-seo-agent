"""Surfaceo MCP server — exposes the toolkit to any MCP client (Claude, ChatGPT, Cursor, Gemini CLI, Codex…).

Run:  surfaceo-mcp                      (stdio, for desktop/CLI clients)
      surfaceo-mcp --http --port 8765   (streamable HTTP, for remote connectors like ChatGPT)

Write actions (fix apply) default to dry-run; the model must pass apply=True explicitly.
"""
from __future__ import annotations

import argparse
import json

from . import __version__, config

try:  # MCP Python SDK v2
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:  # v1
    from mcp.server.fastmcp import FastMCP as _Server  # type: ignore

INSTRUCTIONS = (
    "Surfaceo audits websites for Google and AI search (GEO/AEO), validates and generates schema, tracks AI "
    "visibility, analyses GSC/GA4/Ahrefs/Semrush data, and applies fixes. Report only what tool results show; "
    "never invent metrics. Prefer `audit_site` with summary=True first, then drill into findings. Fixes: call "
    "`plan_fixes`, fill in every proposed value from real page facts, show the user the plan, and only call "
    "`apply_fixes` with apply=True after the user approves."
)
mcp = _Server("surfaceo", instructions=INSTRUCTIONS)
_cfg = config.load()
_last_audit: dict = {}


def _safe(fn):
    """Return {"error": ...} to the model instead of a stack trace."""
    import functools

    @functools.wraps(fn)
    def wrapper(*a, **kw):
        try:
            return fn(*a, **kw)
        except Exception as e:  # noqa: BLE001 — surfaced to the model as data
            return {"error": f"{type(e).__name__}: {e}"}
    return wrapper


def _compact(res: dict, limit: int = 60) -> dict:
    return {
        "url": res["url"], "scores": res["scores"], "summary": res["summary"], "pages_crawled": res["pages_crawled"],
        "findings": [f for f in res["findings"] if f["severity"] != "info"][:limit],
        "info_notes": [f["title"] for f in res["findings"] if f["severity"] == "info"][:10],
        "ai_crawlers": res["ai_crawlers"], "llms_txt": res["llms_txt"],
        "total_findings": len(res["findings"]),
    }


@mcp.tool()
@_safe
def audit_site(url: str, max_pages: int = 30, checks: str = "", pagespeed: bool = False, local: bool = False,
               business_name: str = "", business_phone: str = "", service_areas: str = "", summary: bool = True) -> dict:
    """Crawl and audit a website for technical SEO, on-page, schema, content/E-E-A-T, GEO (AI search), AEO and local SEO.

    checks: optional comma list (technical,onpage,schema,content,geo,aeo,local). pagespeed adds Core Web Vitals.
    local forces local SEO checks; business_* and service_areas (comma list) enable NAP and location-page checks.
    """
    from .audit import run_audit
    from .monitor import save_snapshot
    biz = {k: v for k, v in {"name": business_name, "phone": business_phone,
                             "areas": [a.strip() for a in service_areas.split(",") if a.strip()]}.items() if v}
    res = run_audit(url, max_pages=min(max_pages, 200), checks=checks.split(",") if checks else None,
                    pagespeed=pagespeed, local=True if local else None, business=biz or None)
    save_snapshot(res, str(config.data_dir(_cfg)))
    _last_audit.clear()
    _last_audit.update(res)
    return _compact(res) if summary else res


@mcp.tool()
@_safe
def get_findings(category: str = "", severity: str = "", url_contains: str = "", limit: int = 100) -> list:
    """Filter findings from the most recent audit_site run (category, severity, URL substring)."""
    fs = _last_audit.get("findings", [])
    return [f for f in fs if (not category or f["category"] == category) and (not severity or f["severity"] == severity)
            and (not url_contains or url_contains in f["url"])][:limit]


@mcp.tool()
@_safe
def audit_page(url: str, local: bool = False) -> dict:
    """Audit one URL only (fast). Includes page summary and findings."""
    from .audit import run_audit
    return _compact(run_audit(url, max_pages=1, local=True if local else None))


@mcp.tool()
@_safe
def ai_crawler_access(url: str) -> dict:
    """Which AI search and training crawlers (OAI-SearchBot, GPTBot, PerplexityBot, ClaudeBot, Google-Extended…) robots.txt blocks."""
    from urllib.parse import urljoin

    from .checks.geo import ai_crawler_access as acc
    from .fetch import Fetcher
    r = Fetcher().get(urljoin(url if "://" in url else "https://" + url, "/robots.txt"))
    return {"robots_txt_status": r.status, "bots": acc(r.text if r.ok else None)}


@mcp.tool()
@_safe
def validate_schema(url: str) -> dict:
    """Extract and validate all JSON-LD on a page against required/recommended properties."""
    from .checks.schema import validate_object
    from .crawler import crawl
    site = crawl(url, max_pages=1, check_links=False, use_sitemap=False)
    pd = next(iter(site.pages.values()))
    return {"blocks": pd.jsonld, "parse_errors": pd.jsonld_errors,
            "issues": [{"type": o.get("@type"), "issues": validate_object(o)} for o in pd.jsonld]}


@mcp.tool()
@_safe
def generate_schema(schema_type: str, data_json: str) -> dict:
    """Build JSON-LD from facts. schema_type e.g. LocalBusiness, Plumber, Organization, FAQPage, Article, Service, BreadcrumbList.

    data_json: JSON object of facts (name, url, telephone, streetAddress, addressLocality, addressRegion, postalCode,
    addressCountry, latitude, longitude, areaServed, hours, sameAs, faqs[{question,answer}], crumbs[{name,url}], ...).
    Only provided facts are emitted.
    """
    from .checks.schema import generate, validate_object
    obj = generate(schema_type, json.loads(data_json or "{}"))
    return {"jsonld": obj, "issues": validate_object(obj)}


@mcp.tool()
@_safe
def core_web_vitals(url: str, strategy: str = "mobile") -> dict:
    """Core Web Vitals from PageSpeed Insights: real-user CrUX field data (LCP, INP, CLS) and Lighthouse lab data."""
    from .performance import findings_from, pagespeed
    r = pagespeed(url, strategy)
    r["findings"] = [f.to_dict() for f in findings_from(r)]
    return r


@mcp.tool()
@_safe
def draft_llms_txt(url: str, name: str = "", summary: str = "") -> str:
    """Draft an llms.txt file for a site from its crawled pages (review before publishing)."""
    from .crawler import crawl
    from .llms_txt import build
    return build(crawl(url, max_pages=60, check_links=False), name, summary)


@mcp.tool()
@_safe
def track_ai_visibility(brand: str, domain: str, prompts: list[str], competitors_json: str = "[]",
                        engines: str = "", max_calls: int = 30) -> dict:
    """Ask ChatGPT (OpenAI), Perplexity and Gemini the given buyer prompts; record brand mentions, citations of your
    domain, competitor share of voice and top cited sources. Needs OPENAI_API_KEY / PERPLEXITY_API_KEY / GEMINI_API_KEY.
    competitors_json: [{"name": "...", "domain": "..."}]."""
    from . import visibility
    r = visibility.run(brand, domain, prompts, json.loads(competitors_json or "[]"),
                       engines.split(",") if engines else None, str(config.data_dir(_cfg)), max_calls=max_calls)
    r["results"] = [{k: v for k, v in x.items() if k != "answer_excerpt"} for x in r["results"]]
    return r


@mcp.tool()
@_safe
def search_data_opportunities(gsc_rows_json: str = "", gsc_previous_rows_json: str = "", ga4_rows_json: str = "",
                              competitor_keywords_json: str = "", gsc_dimensions: str = "query,page") -> dict:
    """Find striking-distance keywords, CTR gaps, cannibalization, content decay, weak-engagement pages and keyword gaps.

    Pass rows as JSON arrays — e.g. straight from a Google Search Console, GA4, Ahrefs or Semrush MCP tool, or parsed
    exports. GSC API rows with "keys" use gsc_dimensions for the key order.
    """
    from .insights import analyse

    def rows(s):
        if not s:
            return None
        data = json.loads(s)
        data = data.get("rows", data) if isinstance(data, dict) else data
        dims = gsc_dimensions.split(",")
        return [dict(r, _dims=dims) if isinstance(r, dict) and "keys" in r else r for r in data]

    return analyse(gsc=rows(gsc_rows_json), gsc_previous=rows(gsc_previous_rows_json),
                   ga4=rows(ga4_rows_json), competitor=rows(competitor_keywords_json))


@mcp.tool()
@_safe
def plan_fixes() -> dict:
    """Build a fix plan from the latest audit_site run. Fill every `proposed: null` before apply_fixes."""
    from .fix import build_plan
    if not _last_audit:
        return {"error": "Run audit_site first."}
    return build_plan(_last_audit)


@mcp.tool()
@_safe
def apply_fixes(plan_json: str, target: str = "wordpress", site: str = "", root: str = "", apply: bool = False) -> dict:
    """Apply a filled fix plan. target 'wordpress' (REST API + surfaceo-connector plugin, needs SURFACEO_WP_USER /
    SURFACEO_WP_APP_PASSWORD) or 'static' (local HTML folder `root`). apply=False is a dry run — only set True after
    the user approves the exact changes. Backups are written for rollback."""
    from .fix import validate_plan
    plan = json.loads(plan_json)
    v = validate_plan(plan)
    if v["errors"]:
        return {"refused": "plan has errors", **v}
    dd = str(config.data_dir(_cfg))
    if target == "static":
        from .fix.static import apply_plan
        res = apply_plan(plan, root, apply=apply, data_dir=dd)
    else:
        from .fix.wordpress import apply_plan
        res = apply_plan(plan, site or plan["site"], apply=apply, data_dir=dd)
    res["skipped"] = v["skipped"]
    return res


@mcp.tool()
@_safe
def monitor_changes(url: str) -> dict:
    """Compare the two most recent audit snapshots of a site: new issues, resolved issues, regressions, score change."""
    from .monitor import diff_latest
    return diff_latest(url, str(config.data_dir(_cfg))) or {"message": "Need two audits of this site first."}


@mcp.tool()
@_safe
def build_report(format: str = "markdown") -> str:
    """Render the latest audit as a client-ready Markdown or white-label HTML report (branding from surfaceo.config.json)."""
    from .report import to_html, to_markdown
    if not _last_audit:
        return "Run audit_site first."
    return to_html(_last_audit, _cfg["branding"]) if format == "html" else to_markdown(_last_audit, _cfg["branding"])


@mcp.tool()
@_safe
def build_proposal(client_name: str = "") -> str:
    """Turn the latest audit into a client proposal (agency mode). Prices come from config, never invented."""
    from .proposal import build
    if not _last_audit:
        return "Run audit_site first."
    return build(_last_audit, _cfg["branding"], client_name, _cfg.get("proposal", {}).get("packages"))


def main() -> None:
    ap = argparse.ArgumentParser(prog="surfaceo-mcp")
    ap.add_argument("--http", action="store_true", help="serve streamable HTTP instead of stdio")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--version", action="version", version=__version__)
    a = ap.parse_args()
    if a.http:
        try:
            mcp.run("streamable-http", host=a.host, port=a.port)
        except TypeError:  # SDK v1 reads host/port from settings
            mcp.settings.host, mcp.settings.port = a.host, a.port
            mcp.run("streamable-http")
    else:
        mcp.run()


if __name__ == "__main__":
    main()
