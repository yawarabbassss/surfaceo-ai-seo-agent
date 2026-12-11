"""Accuracy suite: the bad fixture must trigger every planted issue; the good fixture must stay (almost) clean.

Add a planted issue + expectation here whenever a check is added — this is the project's quality bar.
"""
from surfaceo.audit import run_audit

PLANTED = {
    "jsonld-invalid", "viewport-missing", "lang-missing", "h1-missing", "heading-skip", "img-alt-missing",
    "description-missing", "description-short", "title-short", "title-long", "noindex",
    "canonical-missing", "canonical-cross-domain", "broken-link", "sitemap-missing", "robots-no-sitemap",
    "ai-search-bot-blocked", "ai-training-bot-blocked", "no-entity-schema", "no-localbusiness-schema",
    "nap-multiple-phones", "no-gbp-link", "no-about-page", "no-contact-page", "no-author", "no-date",
    "thin-content", "llms-txt-missing",
}


def test_bad_site_catches_all_planted(bad_site):
    r = run_audit(bad_site + "/", max_pages=20)
    found = {f["id"] for f in r["findings"]}
    missing = PLANTED - found
    assert not missing, f"missed planted issues: {missing}"
    assert r["scores"]["overall"] < 80
    # /services/ shares the title "Home" but is noindexed, so it must NOT count as a duplicate.
    assert "duplicate-title" not in found


def test_bad_site_ai_bots(bad_site):
    r = run_audit(bad_site + "/", max_pages=5)
    bots = r["ai_crawlers"]
    assert bots["OAI-SearchBot"]["blocked"] and bots["PerplexityBot"]["blocked"] and bots["GPTBot"]["blocked"]
    assert not bots["ClaudeBot"]["blocked"] and not bots["Googlebot"]["blocked"]
    sev = {f["title"]: f["severity"] for f in r["findings"] if f["id"].startswith("ai-")}
    assert sev["GPTBot is blocked in robots.txt"] == "info"  # training opt-out is a choice, not an error
    assert sev["OAI-SearchBot is blocked in robots.txt"] == "high"


def test_good_site_is_clean(good_site):
    r = run_audit(good_site + "/", max_pages=20)
    # The test server is plain HTTP, so the HTTPS finding is expected; nothing else above 'low' may fire.
    serious = [f for f in r["findings"] if f["severity"] in ("critical", "high", "medium") and f["id"] != "no-https"]
    assert not serious, serious
    assert r["scores"]["categories"]["schema"] >= 95
    assert r["llms_txt"] is True
    assert len(r["sitemaps"]) == 1
    assert r["pages_crawled"] >= 5


def test_local_business_checks(good_site):
    r = run_audit(good_site + "/", max_pages=10, business={"name": "Acme Plumbing", "phone": "+1 512 555 0199",
                                                            "areas": ["Austin", "Round Rock", "Pflugerville"]})
    ids = {f["id"]: f for f in r["findings"]}
    assert "nap-phone-mismatch" in ids
    assert "missing-location-pages" in ids and "Pflugerville" in ids["missing-location-pages"]["evidence"]
    assert "Austin" not in ids["missing-location-pages"]["evidence"]
