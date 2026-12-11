"""Surfaceo command line. Every command prints JSON (default) or writes the requested file, so any LLM agent can drive it."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from . import __version__, config


def _out(obj, path: str | None = None) -> None:
    text = obj if isinstance(obj, str) else json.dumps(obj, indent=2, ensure_ascii=False, default=str)
    if path:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(text, encoding="utf-8")
        print(json.dumps({"written": str(Path(path).resolve())}))
    else:
        sys.stdout.write(text + "\n")


def _load_json(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _business(args, cfg) -> dict | None:
    b = {}
    if getattr(args, "client", None):
        b = dict(cfg["clients"].get(args.client, {}).get("business", {}))
    for k in ("name", "phone"):
        v = getattr(args, f"business_{k}", None)
        if v:
            b[k] = v
    if getattr(args, "areas", None):
        b["areas"] = [a.strip() for a in args.areas.split(",") if a.strip()]
    return b or None


def cmd_audit(args, cfg):
    from .audit import run_audit
    from .monitor import save_snapshot
    from .report import to_html, to_markdown
    url = args.url or (cfg["clients"].get(args.client, {}).get("url") if args.client else None)
    if not url:
        sys.exit("audit: give a URL or --client")
    checks = args.checks.split(",") if args.checks else None
    res = run_audit(url, max_pages=args.max_pages, checks=checks, pagespeed=args.pagespeed,
                    local=True if args.local else None, business=_business(args, cfg), delay=args.delay,
                    respect_robots=not args.ignore_robots)
    if args.snapshot:
        res["snapshot"] = save_snapshot(res, str(config.data_dir(cfg)))
    fmt = args.format
    if fmt == "md":
        _out(to_markdown(res, cfg["branding"]), args.output)
    elif fmt == "html":
        _out(to_html(res, cfg["branding"]), args.output or "surfaceo-report.html")
    else:
        if args.summary:
            res = {k: res[k] for k in ("url", "scores", "summary", "pages_crawled")} | {
                "top_findings": [f for f in res["findings"] if f["severity"] in ("critical", "high")][:25]}
        _out(res, args.output)


def cmd_page(args, cfg):
    from .audit import run_audit
    _out(run_audit(args.url, max_pages=1, local=True if args.local else None), args.output)


def cmd_report(args, cfg):
    from .report import to_html, to_markdown
    res = _load_json(args.audit)
    _out(to_html(res, cfg["branding"]) if args.format == "html" else to_markdown(res, cfg["branding"]), args.output)


def cmd_schema(args, cfg):
    from .checks.schema import generate, validate_object
    if args.action == "generate":
        data = _load_json(args.data) if args.data and os.path.exists(args.data) else json.loads(args.data or "{}")
        obj = generate(args.type, data)
        _out({"jsonld": obj, "html": '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + "</script>",
              "issues": validate_object(obj)}, args.output)
    else:
        from .crawler import crawl
        site = crawl(args.url, max_pages=1, check_links=False, use_sitemap=False)
        pd = next(iter(site.pages.values()))
        _out({"url": args.url, "blocks": pd.jsonld, "parse_errors": pd.jsonld_errors,
              "issues": [{"type": o.get("@type"), "issues": validate_object(o)} for o in pd.jsonld]}, args.output)


def cmd_perf(args, cfg):
    from .performance import findings_from, pagespeed
    r = pagespeed(args.url, strategy=args.strategy)
    r["findings"] = [f.to_dict() for f in findings_from(r)]
    _out(r, args.output)


def cmd_robots(args, cfg):
    from .checks.geo import ai_crawler_access
    from .fetch import Fetcher
    url = args.url if "://" in args.url else "https://" + args.url
    from urllib.parse import urljoin
    r = Fetcher().get(urljoin(url, "/robots.txt"))
    _out({"robots_txt_status": r.status, "ai_crawlers": ai_crawler_access(r.text if r.ok else None)}, args.output)


def cmd_llms(args, cfg):
    from .crawler import crawl
    from .llms_txt import build
    site = crawl(args.url, max_pages=args.max_pages, check_links=False)
    _out(build(site, args.name or "", args.summary or ""), args.output)


def cmd_visibility(args, cfg):
    from . import visibility
    c = cfg["clients"].get(args.client, {}) if args.client else {}
    prompts = c.get("prompts", [])
    if args.prompts:
        p = Path(args.prompts)
        prompts = [l.strip() for l in p.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")] \
            if p.exists() else [x.strip() for x in args.prompts.split("|") if x.strip()]
    brand = args.brand or c.get("business", {}).get("name")
    domain = args.domain or c.get("url")
    comps = c.get("competitors", [])
    if args.competitors:
        comps = [{"name": x.split("=")[0].strip(), "domain": (x.split("=") + [""])[1].strip()} for x in args.competitors.split(",")]
    if not (brand and domain and prompts):
        sys.exit("visibility: need --brand, --domain and --prompts (file or 'q1|q2') or a configured --client")
    engines = args.engines.split(",") if args.engines else None
    if args.history:
        _out([h["summary"] | {"run_at": h["run_at"]} for h in visibility.history(brand, str(config.data_dir(cfg)))], args.output)
        return
    _out(visibility.run(brand, domain, prompts, comps, engines, str(config.data_dir(cfg)),
                        max_calls=args.max_calls or cfg["budget"]["max_api_calls_per_run"]), args.output)


def cmd_insights(args, cfg):
    from .insights import analyse
    _out(analyse(gsc=args.gsc, gsc_previous=args.gsc_previous, ga4=args.ga4, competitor=args.competitor), args.output)


def cmd_fix(args, cfg):
    from .fix import build_plan, load_plan, save_plan, validate_plan
    dd = str(config.data_dir(cfg))
    if args.action == "plan":
        plan = build_plan(_load_json(args.audit))
        save_plan(plan, args.output or "surfaceo-fixes.json")
        print(json.dumps({"written": args.output or "surfaceo-fixes.json", "changes": len(plan["changes"])}))
    elif args.action == "validate":
        _out(validate_plan(load_plan(args.plan)))
    elif args.action == "apply":
        plan = load_plan(args.plan)
        v = validate_plan(plan)
        if v["errors"]:
            _out({"refused": "plan has errors", **v})
            sys.exit(2)
        if args.target == "wordpress":
            from .fix.wordpress import apply_plan
            res = apply_plan(plan, args.site or plan["site"], apply=args.apply, data_dir=dd)
        else:
            from .fix.static import apply_plan
            if not args.root:
                sys.exit("fix apply --target static needs --root <folder with the site's HTML files>")
            res = apply_plan(plan, args.root, apply=args.apply, data_dir=dd)
        res["skipped"] = v["skipped"]
        _out(res)
    elif args.action == "rollback":
        if args.backup.endswith(".json"):
            from .fix.wordpress import rollback
        else:
            from .fix.static import rollback
        _out(rollback(args.backup))


def cmd_monitor(args, cfg):
    from . import monitor
    dd = str(config.data_dir(cfg))
    if args.action == "run":
        from .audit import run_audit
        res = run_audit(args.url, max_pages=args.max_pages)
        monitor.save_snapshot(res, dd)
    d = monitor.diff_latest(args.url, dd)
    if d is None:
        _out({"message": "Need at least two snapshots. Run `surfaceo monitor run <url>` again later."})
        return
    _out(monitor.to_markdown(d) if args.format == "md" else d, args.output)
    if args.fail_on_regression and d["regressions"]:
        sys.exit(3)


def cmd_proposal(args, cfg):
    from .proposal import build
    _out(build(_load_json(args.audit), cfg["branding"], args.client_name or "", cfg.get("proposal", {}).get("packages")),
         args.output)


def cmd_init(args, cfg):
    p = Path("surfaceo.config.json")
    if p.exists() and not args.force:
        sys.exit("surfaceo.config.json already exists (use --force)")
    sample = json.loads(json.dumps(config.DEFAULTS))
    sample["clients"] = {"example": {"url": "https://example.com",
                                     "business": {"name": "Example Plumbing", "phone": "+1 555 010 0000",
                                                  "areas": ["Austin", "Round Rock"]},
                                     "competitors": [{"name": "Rival Plumbing", "domain": "rivalplumbing.com"}],
                                     "prompts": ["best plumber in Austin", "emergency plumber Austin open now"]}}
    sample["proposal"] = {"packages": [{"name": "Foundations", "includes": "Fix critical issues + schema", "price": "<your price>"}]}
    p.write_text(json.dumps(sample, indent=2))
    print(json.dumps({"written": str(p.resolve())}))


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="surfaceo", description="Open-source AI SEO, GEO & AEO agent toolkit")
    ap.add_argument("--version", action="version", version=f"surfaceo {__version__}")
    ap.add_argument("--config", help="path to surfaceo.config.json")
    sub = ap.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("audit", help="full site audit (technical, on-page, schema, content, GEO, AEO, local)")
    a.add_argument("url", nargs="?")
    a.add_argument("--client")
    a.add_argument("--max-pages", type=int, default=50)
    a.add_argument("--checks", help="comma list: technical,onpage,schema,content,geo,aeo,local")
    a.add_argument("--pagespeed", action="store_true", help="add Core Web Vitals via PageSpeed Insights")
    a.add_argument("--local", action="store_true", help="force local SEO checks")
    a.add_argument("--business-name")
    a.add_argument("--business-phone")
    a.add_argument("--areas", help="comma list of service-area cities")
    a.add_argument("--delay", type=float, default=0.0, help="seconds between requests")
    a.add_argument("--ignore-robots", action="store_true", help="audit your own site even where robots.txt disallows")
    a.add_argument("--snapshot", action="store_true", help="save for monitoring diffs")
    a.add_argument("--summary", action="store_true", help="compact JSON for chat context")
    a.add_argument("--format", choices=["json", "md", "html"], default="json")
    a.add_argument("-o", "--output")
    a.set_defaults(fn=cmd_audit)

    p = sub.add_parser("page", help="audit a single URL")
    p.add_argument("url")
    p.add_argument("--local", action="store_true")
    p.add_argument("-o", "--output")
    p.set_defaults(fn=cmd_page)

    r = sub.add_parser("report", help="render an audit JSON as Markdown or white-label HTML")
    r.add_argument("audit")
    r.add_argument("--format", choices=["md", "html"], default="html")
    r.add_argument("-o", "--output")
    r.set_defaults(fn=cmd_report)

    s = sub.add_parser("schema", help="validate a page's structured data or generate JSON-LD")
    s.add_argument("action", choices=["validate", "generate"])
    s.add_argument("url", nargs="?")
    s.add_argument("--type", default="LocalBusiness")
    s.add_argument("--data", help="JSON string or file with the facts to encode")
    s.add_argument("-o", "--output")
    s.set_defaults(fn=cmd_schema)

    pf = sub.add_parser("perf", help="Core Web Vitals (PageSpeed Insights + CrUX)")
    pf.add_argument("url")
    pf.add_argument("--strategy", choices=["mobile", "desktop"], default="mobile")
    pf.add_argument("-o", "--output")
    pf.set_defaults(fn=cmd_perf)

    rb = sub.add_parser("robots", help="AI crawler access report from robots.txt")
    rb.add_argument("url")
    rb.add_argument("-o", "--output")
    rb.set_defaults(fn=cmd_robots)

    l = sub.add_parser("llms-txt", help="draft an llms.txt from the site")
    l.add_argument("url")
    l.add_argument("--name")
    l.add_argument("--summary")
    l.add_argument("--max-pages", type=int, default=60)
    l.add_argument("-o", "--output")
    l.set_defaults(fn=cmd_llms)

    v = sub.add_parser("visibility", help="track brand mentions/citations in ChatGPT, Perplexity, Gemini")
    v.add_argument("--client")
    v.add_argument("--brand")
    v.add_argument("--domain")
    v.add_argument("--prompts", help="file (one prompt per line) or 'prompt 1|prompt 2'")
    v.add_argument("--competitors", help="'Name=domain.com,Other=other.com'")
    v.add_argument("--engines", help="perplexity,openai,gemini")
    v.add_argument("--max-calls", type=int)
    v.add_argument("--history", action="store_true", help="show past run summaries")
    v.add_argument("-o", "--output")
    v.set_defaults(fn=cmd_visibility)

    i = sub.add_parser("insights", help="opportunities from GSC / GA4 / Ahrefs / Semrush exports")
    i.add_argument("--gsc", help="GSC export (CSV/JSON), ideally query+page")
    i.add_argument("--gsc-previous", help="GSC export for the previous period (for decay)")
    i.add_argument("--ga4", help="GA4 landing page export")
    i.add_argument("--competitor", help="Ahrefs/Semrush organic keywords export of a competitor")
    i.add_argument("-o", "--output")
    i.set_defaults(fn=cmd_insights)

    fx = sub.add_parser("fix", help="plan, validate, apply (dry-run by default) and roll back fixes")
    fx.add_argument("action", choices=["plan", "validate", "apply", "rollback"])
    fx.add_argument("--audit", help="audit JSON (for plan)")
    fx.add_argument("--plan", default="surfaceo-fixes.json")
    fx.add_argument("--target", choices=["wordpress", "static"], default="wordpress")
    fx.add_argument("--site", help="WordPress base URL")
    fx.add_argument("--root", help="folder with static HTML files")
    fx.add_argument("--apply", action="store_true", help="actually write changes (default is a dry run)")
    fx.add_argument("--backup", help="backup file/folder to roll back")
    fx.add_argument("-o", "--output")
    fx.set_defaults(fn=cmd_fix)

    m = sub.add_parser("monitor", help="snapshot + regression diff (use in cron or CI)")
    m.add_argument("action", choices=["run", "diff"])
    m.add_argument("url")
    m.add_argument("--max-pages", type=int, default=50)
    m.add_argument("--format", choices=["json", "md"], default="md")
    m.add_argument("--fail-on-regression", action="store_true")
    m.add_argument("-o", "--output")
    m.set_defaults(fn=cmd_monitor)

    pr = sub.add_parser("proposal", help="client proposal from an audit (agency mode)")
    pr.add_argument("audit")
    pr.add_argument("--client-name")
    pr.add_argument("-o", "--output")
    pr.set_defaults(fn=cmd_proposal)

    it = sub.add_parser("init", help="create surfaceo.config.json (branding, clients, budgets)")
    it.add_argument("--force", action="store_true")
    it.set_defaults(fn=cmd_init)

    args = ap.parse_args(argv)
    cfg = config.load(args.config)
    try:
        args.fn(args, cfg)
    except (RuntimeError, FileNotFoundError, ValueError) as e:
        print(json.dumps({"error": str(e)}), file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        sys.exit(130)


if __name__ == "__main__":
    main()
