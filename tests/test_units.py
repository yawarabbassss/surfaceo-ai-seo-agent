import json

from surfaceo import insights, monitor, proposal, report
from surfaceo.audit import run_audit
from surfaceo.checks.geo import ai_crawler_access
from surfaceo.checks.schema import generate, validate_object
from surfaceo.config import DEFAULTS
from surfaceo.fix import build_plan, validate_plan
from surfaceo.fix.static import apply_plan, apply_to_html, rollback
from surfaceo.parse import parse_page
from surfaceo.visibility import analyse_answer, summarise


def test_robots_grouped_agents():
    rb = "User-agent: GPTBot\nUser-agent: ClaudeBot\nDisallow: /\n\nUser-agent: *\nAllow: /\n"
    a = ai_crawler_access(rb)
    assert a["GPTBot"]["blocked"] and a["ClaudeBot"]["blocked"]
    assert not a["OAI-SearchBot"]["blocked"]


def test_robots_wildcard_blocks_everyone():
    a = ai_crawler_access("User-agent: *\nDisallow: /\n")
    assert all(v["blocked"] for v in a.values())


def test_parse_signals():
    html = """<html lang="en"><head><title>T</title><meta name="description" content="d">
    <script type="application/ld+json">{"@graph":[{"@type":"Organization","name":"X"}]}</script></head>
    <body><h1>A</h1><h2>How does it work?</h2><p>It works by doing one simple thing very well, every single time, for every customer who asks us to help.</p>
    <a href="tel:+1 (512) 555-0100">call</a><img src="a.png"></body></html>"""
    pd = parse_page("https://x.com/", html)
    assert pd.types == ["Organization"]
    assert pd.question_headings == ["How does it work?"] and pd.answer_after_question == 1
    assert pd.tel_links == ["+15125550100"]
    assert pd.images[0]["alt"] == ""


def test_schema_generate_only_given_facts():
    obj = generate("Plumber", {"name": "Acme", "telephone": "1", "addressLocality": "Austin", "areaServed": ["Austin"]})
    assert obj["@type"] == "Plumber" and obj["address"]["addressLocality"] == "Austin"
    assert "geo" not in obj and "priceRange" not in obj
    issues = [m for s, m in validate_object(obj) if s == "medium"]
    assert any("streetAddress" in m for m in issues)


def test_faq_generation_valid():
    obj = generate("FAQPage", {"faqs": [{"question": "Q?", "answer": "A."}]})
    assert not [i for i in validate_object(obj) if i[0] == "high"]


def test_fix_plan_and_static_apply(bad_site, tmp_site, tmp_path):
    audit = run_audit(bad_site + "/", max_pages=10)
    plan = build_plan(audit)
    urls = {c["url"] for c in plan["changes"]}
    assert bad_site + "/" in urls
    v = validate_plan(plan)
    assert not v["errors"] and v["skipped"]  # unfilled proposals are skipped, not errors
    home = next(c for c in plan["changes"] if c["url"] == bad_site + "/")
    home["title"]["proposed"] = "Acme Plumbing | 24/7 Emergency Plumbers in Austin, TX"
    home["meta_description"]["proposed"] = ("Leaking pipe or no hot water? Acme Plumbing sends licensed Austin plumbers "
                                            "fast, with upfront prices. Call now or book online.")
    for img in home["image_alt"]["images"]:
        img["proposed"] = "Acme Plumbing service van"
    home["lang"]["proposed"] = "en"
    home.pop("schema", None)
    home.pop("og", None)
    plan["changes"] = [home]
    dd = str(tmp_path / "data")
    dry = apply_plan(plan, str(tmp_site), apply=False, data_dir=dd)
    assert dry["changed_files"] == ["index.html"]
    assert "Acme Plumbing | 24/7" not in (tmp_site / "index.html").read_text()
    res = apply_plan(plan, str(tmp_site), apply=True, data_dir=dd)
    out = (tmp_site / "index.html").read_text()
    assert "<title>Acme Plumbing | 24/7 Emergency Plumbers in Austin, TX</title>" in out
    assert 'name="viewport"' in out and 'lang="en"' in out and 'alt="Acme Plumbing service van"' in out
    rollback(res["backup"])
    assert "<title>Home</title>" in (tmp_site / "index.html").read_text()


def test_static_never_overwrites_existing_alt():
    html = '<html><head></head><body><img src="/a.jpg" alt="Existing"></body></html>'
    out = apply_to_html(html, {"image_alt": {"images": [{"src": "http://x/a.jpg", "proposed": "New"}]}})
    assert 'alt="Existing"' in out and "New" not in out


def test_plan_rejects_bad_lengths():
    plan = {"changes": [{"url": "https://x.com/", "title": {"proposed": "x" * 120}}]}
    assert validate_plan(plan)["errors"]


def test_reports_and_proposal(bad_site):
    audit = run_audit(bad_site + "/", max_pages=10)
    html = report.to_html(audit, DEFAULTS["branding"])
    assert "<!DOCTYPE html>" in html and "#0F3D2E" in html and "Fix now" in html
    md = report.to_markdown(audit)
    assert "Overall score" in md
    prop = proposal.build(audit, DEFAULTS["branding"], "Acme")
    assert "Acme" in prop and "$" not in prop.split("## Investment")[1]  # never invents prices


def test_monitor_diff(bad_site, good_site, tmp_path):
    a = run_audit(bad_site + "/", max_pages=5)
    b = json.loads(json.dumps(a))
    b["audited_at"] = "2099-01-01T00:00:00+00:00"
    b["findings"] = [f for f in b["findings"] if f["id"] != "broken-link"] + [
        {"id": "noindex", "category": "technical", "severity": "critical", "title": "Page is set to noindex",
         "url": a["url"], "evidence": "", "fix": "", "fixable": False, "source": "crawl"}]
    d = monitor.diff(a, b)
    assert any(f["id"] == "broken-link" for f in d["resolved"])
    assert d["regressions"] and d["regressions"][0]["id"] == "noindex"


GSC = [
    {"query": "emergency plumber austin", "page": "https://x.com/a", "clicks": 10, "impressions": 2000, "ctr": 0.005, "position": 6.2},
    {"query": "emergency plumber austin", "page": "https://x.com/b", "clicks": 5, "impressions": 900, "ctr": 0.0055, "position": 9.1},
    {"query": "water heater repair", "page": "https://x.com/c", "clicks": 120, "impressions": 1000, "ctr": 0.12, "position": 3.1},
    {"query": "how to fix a leaking pipe", "page": "https://x.com/d", "clicks": 3, "impressions": 400, "ctr": 0.0075, "position": 12},
] + [{"query": f"q{i}", "page": f"https://x.com/p{i}", "clicks": 60, "impressions": 1000, "ctr": 0.06, "position": 6} for i in range(5)]


def test_insights():
    rows = insights.load(GSC)
    sd = insights.striking_distance(rows)
    assert sd[0]["query"] == "emergency plumber austin"
    gaps = insights.ctr_gaps(rows)
    assert any(g["query"] == "emergency plumber austin" for g in gaps)
    can = insights.cannibalization(rows)
    assert can and can[0]["query"] == "emergency plumber austin" and len(can[0]["pages"]) == 2
    qq = insights.question_queries(rows)
    assert qq[0]["query"] == "how to fix a leaking pipe"
    prev = [dict(r, clicks=r["clicks"] * 3) for r in GSC]
    dec = insights.decay(rows, insights.load(prev), key="page")
    assert dec


def test_insights_csv_aliases(tmp_path):
    p = tmp_path / "Queries.csv"
    p.write_text("Top queries,Clicks,Impressions,CTR,Position\nplumber austin,10,500,2%,7.5\n", encoding="utf-8")
    rows = insights.load(str(p))
    assert rows[0] == {"query": "plumber austin", "clicks": 10.0, "impressions": 500.0, "ctr": 0.02, "position": 7.5}


def test_gsc_api_rows():
    rows = insights.load([{"keys": ["plumber", "https://x.com/"], "_dims": ["query", "page"], "clicks": 1,
                           "impressions": 10, "ctr": 0.1, "position": 4}])
    assert rows[0]["query"] == "plumber" and rows[0]["page"] == "https://x.com/"


def test_visibility_analysis():
    ans = {"text": "Top picks: Rival Plumbing and Acme Plumbing are both well reviewed.",
           "citations": ["https://www.acmeplumbing.com/reviews", "https://yelp.com/x"]}
    a = analyse_answer(ans, "Acme Plumbing", "acmeplumbing.com", [{"name": "Rival Plumbing", "domain": "rival.com"}])
    assert a["mentioned"] and a["cited"] and a["competitors"]["Rival Plumbing"]["mentioned"]
    s = summarise([{"prompt": "p", "engine": "perplexity", **a}], [{"name": "Rival Plumbing"}])
    assert s["mention_rate"] == 1.0 and s["share_of_voice"]["you"] == 0.5


def test_unreachable_site_is_not_scored():
    import pytest

    from surfaceo.audit import AuditError
    with pytest.raises(AuditError):
        run_audit("http://127.0.0.1:9/", max_pages=2)


def test_report_keeps_distinct_issues(bad_site):
    audit = run_audit(bad_site + "/", max_pages=10)
    rows = report._group(audit["findings"])
    titles = [r["title"] for r in rows]
    assert "OAI-SearchBot is blocked in robots.txt" in titles and "PerplexityBot is blocked in robots.txt" in titles
    desc = [r for r in rows if r["id"] == "description-missing"]
    assert len(desc) == 1 and len(desc[0]["urls"]) == 2
