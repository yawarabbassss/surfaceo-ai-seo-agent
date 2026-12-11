"""Markdown and white-label HTML reports from an audit result."""
from __future__ import annotations

import html
import re
from collections import defaultdict

from .config import DEFAULTS

CAT_LABEL = {"technical": "Technical SEO", "onpage": "On-page SEO", "schema": "Structured data", "content": "Content & E-E-A-T",
             "geo": "GEO (AI search)", "aeo": "AEO (answer engines)", "local": "Local SEO", "performance": "Performance / CWV"}
SEV_ORDER = ["critical", "high", "medium", "low", "info"]


def _group(findings: list[dict]) -> list[dict]:
    """Collapse the same issue across pages into one row with an affected-URL list."""
    g: dict = {}
    for f in findings:
        # Same issue on many pages ("3 images…", "5 images…") groups together; different subjects
        # (e.g. two different blocked bots) stay separate rows.
        k = (f["category"], f["id"], f["severity"], re.sub(r"\d+(\.\d+)?", "#", f["title"]))
        if k not in g:
            g[k] = {**f, "urls": []}
        if f["url"] and f["url"] not in g[k]["urls"]:
            g[k]["urls"].append(f["url"])
    rows = list(g.values())
    rows.sort(key=lambda r: (SEV_ORDER.index(r["severity"]), -len(r["urls"])))
    return rows


def action_plan(result: dict) -> dict:
    rows = [r for r in _group(result["findings"]) if r["severity"] != "info"]
    return {
        "fix_now": [r for r in rows if r["severity"] in ("critical", "high")],
        "quick_wins": [r for r in rows if r["severity"] in ("medium", "low") and r["fixable"]],
        "plan": [r for r in rows if r["severity"] in ("medium", "low") and not r["fixable"]],
    }


def to_markdown(result: dict, branding: dict | None = None) -> str:
    b = {**DEFAULTS["branding"], **(branding or {})}
    s = result["scores"]
    L = [f"# SEO, GEO & AEO audit — {result['url']}", "",
         f"_Prepared by {b['agency_name']} · {result['audited_at']} · {result['pages_crawled']} pages crawled_", "",
         f"## Overall score: {s['overall']}/100 (grade {s['grade']})", "", "| Area | Score |", "|---|---|"]
    for c, v in s["categories"].items():
        L.append(f"| {CAT_LABEL[c]} | {v} |")
    L += ["", "Issues: " + ", ".join(f"{result['summary'].get(k, 0)} {k}" for k in SEV_ORDER), ""]
    ap = action_plan(result)
    for title, key in (("Fix now (critical & high)", "fix_now"), ("Quick wins (auto-fixable)", "quick_wins"),
                       ("Planned improvements", "plan")):
        if not ap[key]:
            continue
        L += [f"## {title}", ""]
        for r in ap[key]:
            n = len(r["urls"])
            L.append(f"- **[{r['severity'].upper()}] {r['title']}** — {CAT_LABEL[r['category']]}" + (f" · {n} URL(s)" if n else ""))
            if r["evidence"]:
                L.append(f"  - Evidence: {r['evidence']}")
            if r["fix"]:
                L.append(f"  - Fix: {r['fix']}")
            for u in r["urls"][:5]:
                L.append(f"  - {u}")
            if n > 5:
                L.append(f"  - …and {n - 5} more")
        L.append("")
    ai = result.get("ai_crawlers") or {}
    if ai:
        L += ["## AI crawler access", "", "| Bot | Purpose | Status |", "|---|---|---|"]
        for bot, i in ai.items():
            L.append(f"| {bot} | {i['purpose']} | {'BLOCKED' if i['blocked'] else 'allowed'} |")
        L.append("")
    perf = result.get("performance")
    if perf and not perf.get("error"):
        L += ["## Performance (mobile)", "", f"Lighthouse score: {perf['score']}/100", ""]
        for m, v in perf.get("field", {}).items():
            L.append(f"- {m} p75: {v['p75']} ({v['category']})")
        L.append("")
    info = [r for r in _group(result["findings"]) if r["severity"] == "info"]
    if info:
        L += ["## Notes", ""] + [f"- {r['title']}: {r['evidence']}" for r in info] + [""]
    L.append(f"---\n{b['footer_note']}")
    return "\n".join(L)


def to_html(result: dict, branding: dict | None = None) -> str:
    b = {**DEFAULTS["branding"], **(branding or {})}
    e = html.escape
    s = result["scores"]
    pc, ac, lc = b["primary_color"], b["accent_color"], b["light_color"]

    def bar(v: int) -> str:
        col = ac if v >= 80 else "#E0A100" if v >= 60 else "#D64545"
        return f'<div class="bar"><span style="width:{v}%;background:{col}"></span></div>'

    cats = "".join(f'<div class="cat"><div class="cl">{e(CAT_LABEL[c])}</div><div class="cv">{v}</div>{bar(v)}</div>'
                   for c, v in s["categories"].items())
    ap = action_plan(result)
    sections = []
    for title, key in (("Fix now", "fix_now"), ("Quick wins", "quick_wins"), ("Planned improvements", "plan")):
        if not ap[key]:
            continue
        items = []
        for r in ap[key]:
            urls = "".join(f"<li>{e(u)}</li>" for u in r["urls"][:8])
            more = f"<li>…and {len(r['urls']) - 8} more</li>" if len(r["urls"]) > 8 else ""
            items.append(
                f'<div class="f"><span class="sev {r["severity"]}">{r["severity"]}</span> <b>{e(r["title"])}</b> '
                f'<span class="muted">· {e(CAT_LABEL[r["category"]])}</span>'
                + (f'<div class="ev">Evidence: {e(r["evidence"])}</div>' if r["evidence"] else "")
                + (f'<div class="fx">Fix: {e(r["fix"])}</div>' if r["fix"] else "")
                + (f"<details><summary>{len(r['urls'])} URL(s)</summary><ul>{urls}{more}</ul></details>" if r["urls"] else "")
                + "</div>")
        sections.append(f"<h2>{e(title)}</h2>" + "".join(items))
    ai_rows = "".join(f"<tr><td>{e(bot)}</td><td>{e(i['purpose'])}</td><td class=\"{'bad' if i['blocked'] else 'ok'}\">"
                      f"{'Blocked' if i['blocked'] else 'Allowed'}</td></tr>" for bot, i in (result.get("ai_crawlers") or {}).items())
    logo = f'<img src="{e(b["logo_url"])}" alt="{e(b["agency_name"])} logo" class="logo">' if b["logo_url"] else ""
    contact = " · ".join(x for x in (b.get("website"), b.get("contact_email")) if x)
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SEO, GEO &amp; AEO audit — {e(result['url'])}</title>
<style>
:root{{--p:{pc};--a:{ac};--l:{lc}}}
body{{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0;color:#1b2b25;background:#f6faf8}}
header{{background:var(--p);color:#fff;padding:28px 40px;display:flex;align-items:center;gap:20px}}
.logo{{height:44px}} header h1{{margin:0;font-size:22px}} header p{{margin:4px 0 0;opacity:.8;font-size:14px}}
main{{max-width:980px;margin:0 auto;padding:28px 24px}}
.hero{{display:flex;gap:24px;align-items:center;background:#fff;border-radius:14px;padding:24px;box-shadow:0 1px 3px #0001}}
.score{{font-size:56px;font-weight:800;color:var(--p)}} .grade{{background:var(--l);color:var(--p);border-radius:8px;padding:4px 12px;font-weight:700}}
.cats{{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:12px;margin:20px 0}}
.cat{{background:#fff;border-radius:12px;padding:14px;box-shadow:0 1px 3px #0001}} .cl{{font-size:13px;color:#557}} .cv{{font-size:26px;font-weight:700}}
.bar{{height:6px;background:#e8eeeb;border-radius:4px;overflow:hidden}} .bar span{{display:block;height:100%}}
h2{{color:var(--p);margin-top:34px}} .f{{background:#fff;border-radius:10px;padding:14px 16px;margin:10px 0;box-shadow:0 1px 2px #0001}}
.sev{{font-size:11px;text-transform:uppercase;font-weight:700;padding:2px 8px;border-radius:6px;color:#fff}}
.critical{{background:#B42318}} .high{{background:#D64545}} .medium{{background:#E0A100}} .low{{background:#6B8F80}} .info{{background:#889}}
.ev,.fx{{font-size:14px;margin-top:6px}} .fx{{color:var(--p)}} .muted{{color:#778;font-size:13px}}
details{{font-size:13px;margin-top:6px}} table{{width:100%;border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden}}
td,th{{padding:8px 12px;border-bottom:1px solid #eef;text-align:left;font-size:14px}} .bad{{color:#B42318;font-weight:700}} .ok{{color:#0a7a4b}}
footer{{text-align:center;color:#778;font-size:13px;padding:30px}}
@media print{{body{{background:#fff}} details{{display:block}} .f{{break-inside:avoid}}}}
</style></head><body>
<header>{logo}<div><h1>SEO, GEO &amp; AEO audit</h1><p>{e(result['url'])} · {e(result['audited_at'][:10])} · prepared by {e(b['agency_name'])}</p></div></header>
<main>
<div class="hero"><div class="score">{s['overall']}</div><div><span class="grade">Grade {s['grade']}</span>
<p>{result['pages_crawled']} pages crawled · {result['summary'].get('critical',0)} critical · {result['summary'].get('high',0)} high ·
{result['summary'].get('medium',0)} medium · {result['summary'].get('low',0)} low</p></div></div>
<div class="cats">{cats}</div>
{''.join(sections)}
<h2>AI crawler access</h2><table><tr><th>Bot</th><th>Used for</th><th>Status</th></tr>{ai_rows}</table>
</main><footer>{e(b['footer_note'])}{(' · ' + e(contact)) if contact else ''}</footer></body></html>"""
