"""Core Web Vitals via Google PageSpeed Insights (lab) + CrUX field data. Key optional (env PAGESPEED_API_KEY)."""
from __future__ import annotations

import os

import requests

from .findings import Finding

PSI = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
# Google's "good" thresholds
THRESH = {"LCP": (2500, 4000), "INP": (200, 500), "CLS": (0.1, 0.25)}
FIELD_KEYS = {"LARGEST_CONTENTFUL_PAINT_MS": "LCP", "INTERACTION_TO_NEXT_PAINT": "INP",
              "CUMULATIVE_LAYOUT_SHIFT_SCORE": "CLS"}


def pagespeed(url: str, strategy: str = "mobile", api_key: str | None = None, timeout: int = 90) -> dict:
    params = {"url": url, "strategy": strategy, "category": "performance"}
    key = api_key or os.getenv("PAGESPEED_API_KEY")
    if key:
        params["key"] = key
    r = requests.get(PSI, params=params, timeout=timeout)
    if r.status_code != 200:
        return {"error": f"PageSpeed API {r.status_code}: {r.text[:200]}"}
    d = r.json()
    lh = d.get("lighthouseResult", {})
    audits = lh.get("audits", {})
    out = {
        "url": url, "strategy": strategy,
        "score": round((lh.get("categories", {}).get("performance", {}).get("score") or 0) * 100),
        "lab": {k: audits.get(a, {}).get("numericValue") for k, a in
                (("LCP", "largest-contentful-paint"), ("CLS", "cumulative-layout-shift"),
                 ("TBT", "total-blocking-time"), ("FCP", "first-contentful-paint"))},
        "field": {},
        "opportunities": [],
    }
    metrics = (d.get("loadingExperience") or {}).get("metrics") or {}
    for k, short in FIELD_KEYS.items():
        if k in metrics:
            p75 = metrics[k].get("percentile")
            if short == "CLS" and p75 is not None:
                p75 = p75 / 100
            out["field"][short] = {"p75": p75, "category": metrics[k].get("category")}
    for aid, a in audits.items():
        det = a.get("details") or {}
        if det.get("type") == "opportunity" and (det.get("overallSavingsMs") or 0) > 300:
            out["opportunities"].append({"id": aid, "title": a.get("title"), "savings_ms": round(det["overallSavingsMs"])})
    out["opportunities"].sort(key=lambda o: -o["savings_ms"])
    return out


def findings_from(result: dict) -> list[Finding]:
    F: list[Finding] = []
    if result.get("error"):
        return [Finding("psi-error", "performance", "info", "PageSpeed Insights unavailable", result.get("url", ""),
                        result["error"], "Set PAGESPEED_API_KEY or retry later.", source="pagespeed")]
    url = result["url"]
    for m, v in result.get("field", {}).items():
        p75 = v.get("p75")
        if p75 is None:
            continue
        good, poor = THRESH[m]
        if p75 > poor:
            F.append(Finding(f"cwv-{m.lower()}-poor", "performance", "high", f"{m} is poor for real users (p75 {p75})", url,
                             "CrUX field data", f"Bring {m} under {good}.", source="pagespeed"))
        elif p75 > good:
            F.append(Finding(f"cwv-{m.lower()}-ni", "performance", "medium", f"{m} needs improvement (p75 {p75})", url,
                             "CrUX field data", f"Bring {m} under {good}.", source="pagespeed"))
    if not result.get("field"):
        lcp = result["lab"].get("LCP")
        if lcp and lcp > 4000:
            F.append(Finding("lab-lcp-poor", "performance", "medium", f"Lab LCP {round(lcp)} ms (no field data yet)", url,
                             "Lighthouse lab data", "Optimise the hero image, server response and render-blocking resources.",
                             source="pagespeed"))
    if result.get("score", 100) < 50:
        F.append(Finding("lighthouse-low", "performance", "medium", f"Lighthouse performance score {result['score']}/100", url,
                         ", ".join(o["title"] for o in result["opportunities"][:3]), "Start with the top opportunities listed.",
                         source="pagespeed"))
    return F
