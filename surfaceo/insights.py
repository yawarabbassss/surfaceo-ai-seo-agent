"""Turn search data into opportunities.

Works with any of:
  * Google Search Console exports (UI CSV or API rows) — query and/or page level
  * GA4 landing-page exports
  * Ahrefs / Semrush / SE Ranking keyword exports (yours or a competitor's)
  * JSON rows returned by a GSC/GA4/Ahrefs/Semrush MCP server (pass a list of dicts)

Column names are matched loosely, so exports from different tools work without editing.
All benchmarks (e.g. expected CTR per position) are computed from the site's own data, not invented.
"""
from __future__ import annotations

import csv
import io
import json
import re
import statistics
from collections import defaultdict

ALIASES = {
    "query": ["query", "top queries", "queries", "keyword", "keywords", "search term", "search query"],
    "page": ["page", "top pages", "pages", "landing page", "landing page + query string", "url", "current url",
             "address", "page path", "page path and screen class", "landing page path"],
    "clicks": ["clicks", "url clicks"],
    "impressions": ["impressions"],
    "ctr": ["ctr", "url ctr"],
    "position": ["position", "average position", "avg. position", "current position", "pos", "rank"],
    "sessions": ["sessions", "engaged sessions"],
    "engagement_rate": ["engagement rate"],
    "conversions": ["conversions", "key events", "goal completions"],
    "volume": ["volume", "search volume", "avg. monthly searches", "sv"],
    "difficulty": ["kd", "keyword difficulty", "difficulty", "kd %"],
    "traffic": ["traffic", "organic traffic", "traffic (desc)"],
}
QUESTION = re.compile(r"^(how|what|why|when|where|who|which|can|do|does|is|are|should|best|vs\b)|\bvs\b|\?", re.I)


def _num(v) -> float:
    if v is None:
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace(",", "")
    pct = s.endswith("%")
    s = s.rstrip("%")
    try:
        f = float(s)
    except ValueError:
        return 0.0
    return f / 100 if pct else f


def normalise_rows(rows: list[dict]) -> list[dict]:
    if not rows:
        return []
    mapping = {}
    for col in rows[0].keys():
        c = str(col).strip().lower()
        for field, names in ALIASES.items():
            if c in names and field not in mapping.values():
                mapping[col] = field
                break
    out = []
    for r in rows:
        # GSC API shape: {"keys": [...], "clicks":..} — keys order given by caller via r["_dims"]
        if "keys" in r and isinstance(r["keys"], list):
            dims = r.get("_dims") or ["query"]
            base = {d: k for d, k in zip(dims, r["keys"])}
            base.update({k: r.get(k) for k in ("clicks", "impressions", "ctr", "position")})
            r = base
            m = {k: k for k in r}
        else:
            m = mapping
        n = {}
        for col, val in r.items():
            f = m.get(col)
            if not f:
                continue
            n[f] = str(val).strip() if f in ("query", "page") else _num(val)
        if "ctr" in n and n["ctr"] > 1:
            n["ctr"] = n["ctr"] / 100
        if "ctr" not in n and n.get("impressions"):
            n["ctr"] = n.get("clicks", 0) / n["impressions"]
        if "engagement_rate" in n and n["engagement_rate"] > 1:
            n["engagement_rate"] /= 100
        out.append(n)
    return out


def load(path_or_rows) -> list[dict]:
    if isinstance(path_or_rows, list):
        return normalise_rows(path_or_rows)
    path = str(path_or_rows)
    with open(path, encoding="utf-8-sig") as fh:
        text = fh.read()
    if path.lower().endswith(".json"):
        data = json.loads(text)
        rows = data.get("rows", data) if isinstance(data, dict) else data
        return normalise_rows(rows)
    # GA4 CSV exports start with '#' comment lines
    lines = [l for l in text.splitlines() if not l.startswith("#")]
    sample = "\n".join(lines[:5])
    dialect = csv.Sniffer().sniff(sample, delimiters=",;\t") if sample else csv.excel
    return normalise_rows(list(csv.DictReader(io.StringIO("\n".join(lines)), dialect=dialect)))


def expected_ctr_by_position(rows: list[dict]) -> dict[int, float]:
    buckets = defaultdict(list)
    for r in rows:
        if r.get("impressions", 0) >= 20 and r.get("position"):
            buckets[min(20, max(1, round(r["position"])))].append(r.get("ctr", 0))
    return {p: statistics.median(v) for p, v in buckets.items() if len(v) >= 3}


def striking_distance(rows: list[dict], min_impressions: int = 50, lo: float = 4, hi: float = 20, top: int = 50) -> list[dict]:
    out = [r for r in rows if lo <= r.get("position", 0) <= hi and r.get("impressions", 0) >= min_impressions]
    out.sort(key=lambda r: (-r["impressions"], r["position"]))
    return [{**r, "action": "Strengthen this page for the query: improve on-page relevance, add internal links with "
                           "matching anchors, expand content to fully answer the intent."} for r in out[:top]]


def ctr_gaps(rows: list[dict], min_impressions: int = 100, top: int = 50) -> list[dict]:
    exp = expected_ctr_by_position(rows)
    out = []
    for r in rows:
        p = round(r.get("position", 0))
        if r.get("impressions", 0) < min_impressions or p not in exp or exp[p] == 0:
            continue
        if r.get("ctr", 0) < exp[p] * 0.6:
            missed = round(r["impressions"] * (exp[p] - r["ctr"]))
            out.append({**r, "site_median_ctr_at_position": round(exp[p], 4), "missed_clicks_est": missed,
                        "action": "Rewrite title and meta description to match the query intent; add schema for richer results."})
    out.sort(key=lambda r: -r["missed_clicks_est"])
    return out[:top]


def cannibalization(rows: list[dict], min_share: float = 0.15, min_impressions: int = 50) -> list[dict]:
    by_q = defaultdict(list)
    for r in rows:
        if r.get("query") and r.get("page"):
            by_q[r["query"]].append(r)
    out = []
    for q, rs in by_q.items():
        tot = sum(r.get("impressions", 0) for r in rs)
        if tot < min_impressions:
            continue
        comp = [r for r in rs if r.get("impressions", 0) / tot >= min_share and r.get("position", 99) <= 30]
        if len(comp) >= 2:
            out.append({"query": q, "impressions": tot,
                        "pages": [{"page": r["page"], "impressions": r["impressions"], "position": round(r["position"], 1)}
                                  for r in sorted(comp, key=lambda x: -x["impressions"])],
                        "action": "Pick one primary page; merge or re-target the others and point internal links to the primary."})
    out.sort(key=lambda r: -r["impressions"])
    return out


def decay(current: list[dict], previous: list[dict], key: str = "page", min_prev_clicks: int = 20, drop: float = 0.3) -> list[dict]:
    prev = defaultdict(float)
    for r in previous:
        if r.get(key):
            prev[r[key]] += r.get("clicks", 0)
    cur = defaultdict(float)
    for r in current:
        if r.get(key):
            cur[r[key]] += r.get("clicks", 0)
    out = []
    for k, pc in prev.items():
        c = cur.get(k, 0)
        if pc >= min_prev_clicks and c <= pc * (1 - drop):
            out.append({key: k, "previous_clicks": pc, "current_clicks": c, "change": round((c - pc) / pc, 3),
                        "action": "Check rankings for its top queries, refresh content and dates, re-check indexing and links."})
    out.sort(key=lambda r: r["current_clicks"] - r["previous_clicks"])
    return out


def weak_engagement(ga4: list[dict], min_sessions: int = 100) -> list[dict]:
    rows = [r for r in ga4 if r.get("sessions", 0) >= min_sessions and "engagement_rate" in r]
    if len(rows) < 3:
        return []
    med = statistics.median(r["engagement_rate"] for r in rows)
    out = [{**r, "site_median_engagement": round(med, 3),
            "action": "Match the page to search intent above the fold; add a clear next step and internal links."}
           for r in rows if r["engagement_rate"] < med * 0.7]
    out.sort(key=lambda r: -r["sessions"])
    return out


def keyword_gaps(competitor_keywords: list[dict], your_queries: list[dict], max_your_position: float = 20,
                 top: int = 100) -> list[dict]:
    yours = {}
    for r in your_queries:
        q = r.get("query", "").lower()
        if q:
            yours[q] = min(yours.get(q, 999), r.get("position", 999) or 999)
    out = []
    for r in competitor_keywords:
        q = r.get("query", "").lower()
        if not q:
            continue
        if yours.get(q, 999) > max_your_position:
            out.append({"keyword": q, "volume": r.get("volume"), "difficulty": r.get("difficulty"),
                        "competitor_position": r.get("position"), "your_position": yours.get(q),
                        "competitor_url": r.get("page")})
    out.sort(key=lambda r: -(r["volume"] or 0))
    return out[:top]


def question_queries(rows: list[dict], min_impressions: int = 10, top: int = 50) -> list[dict]:
    out = [r for r in rows if r.get("query") and QUESTION.search(r["query"]) and r.get("impressions", 0) >= min_impressions]
    out.sort(key=lambda r: -r["impressions"])
    return [{**r, "action": "Answer this as a question heading with a 40–60 word direct answer (AEO/FAQ)."} for r in out[:top]]


def analyse(gsc=None, gsc_previous=None, ga4=None, competitor=None) -> dict:
    res: dict = {}
    g = load(gsc) if gsc is not None else []
    if g:
        res["striking_distance"] = striking_distance(g)
        res["ctr_gaps"] = ctr_gaps(g)
        res["cannibalization"] = cannibalization(g)
        res["question_queries"] = question_queries(g)
    if gsc_previous is not None and g:
        prev = load(gsc_previous)
        key = "page" if any("page" in r for r in g) else "query"
        res["decay"] = decay(g, prev, key=key)
    if ga4 is not None:
        res["weak_engagement"] = weak_engagement(load(ga4))
    if competitor is not None:
        res["keyword_gaps"] = keyword_gaps(load(competitor), g)
    res["counts"] = {k: len(v) for k, v in res.items() if isinstance(v, list)}
    return res
