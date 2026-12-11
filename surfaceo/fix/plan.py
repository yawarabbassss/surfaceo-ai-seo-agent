"""Build a fix plan from audit findings.

A plan is a list of page-level changes. Surfaceo fills in what it can determine deterministically
(canonical, lang, viewport, schema skeletons). Copy such as titles, meta descriptions and alt text
is left as `proposed: null` with context, for the LLM (or a human) to write. Nothing is applied
until `surfaceo fix apply --apply` runs.
"""
from __future__ import annotations

import json
from collections import defaultdict

FIELD_FOR = {
    "title-missing": "title", "title-short": "title", "title-long": "title", "duplicate-title": "title",
    "description-missing": "meta_description", "description-short": "meta_description",
    "description-long": "meta_description", "duplicate-description": "meta_description",
    "canonical-missing": "canonical", "canonical-broken": "canonical", "canonical-scheme": "canonical",
    "lang-missing": "lang", "viewport-missing": "viewport", "img-alt-missing": "image_alt",
    "no-entity-schema": "schema", "no-website-schema": "schema", "no-localbusiness-schema": "schema",
    "faq-without-schema": "schema", "no-breadcrumb-schema": "schema", "og-missing": "og",
}
LIMITS = {"title": (30, 60), "meta_description": (110, 155)}
ALLOWED_FIELDS = {"title", "meta_description", "canonical", "lang", "viewport", "image_alt", "schema", "og"}


def build_plan(audit: dict) -> dict:
    pages = {p["url"]: p for p in audit.get("pages", [])}
    changes: dict = defaultdict(dict)
    for f in audit["findings"]:
        field = FIELD_FOR.get(f["id"])
        if not field or not f.get("fixable"):
            continue
        urls = [f["url"]] if f["url"] else []
        if f["id"].startswith("duplicate-"):
            urls = [u.strip() for u in f["evidence"].split("on:", 1)[-1].split(",") if u.strip().startswith("http")]
        for url in urls:
            p = pages.get(url, {})
            c = changes[url]
            if field == "title":
                c["title"] = {"current": p.get("title", ""), "proposed": None, "why": f["title"],
                              "rules": "30–60 chars, primary keyword first, unique, brand at end if space"}
            elif field == "meta_description":
                c["meta_description"] = {"current": p.get("meta_description", ""), "proposed": None, "why": f["title"],
                                         "rules": "110–155 chars, answer the search intent, include a CTA, unique"}
            elif field == "canonical":
                c["canonical"] = {"current": p.get("canonical", ""), "proposed": url.replace("http://", "https://", 1),
                                  "why": f["title"]}
            elif field == "lang":
                c["lang"] = {"current": "", "proposed": "en", "why": "Missing <html lang> — confirm language"}
            elif field == "viewport":
                c["viewport"] = {"proposed": "width=device-width, initial-scale=1", "why": f["title"]}
            elif field == "image_alt":
                srcs = [s.strip() for s in f["evidence"].split(",") if s.strip()]
                c["image_alt"] = {"images": [{"src": s, "proposed": None} for s in srcs],
                                  "why": f["title"], "rules": "Describe the image plainly; no keyword stuffing; <125 chars"}
            elif field == "schema":
                c.setdefault("schema", {"proposed": [], "why": []})
                c["schema"]["why"].append(f["title"])
            elif field == "og":
                c["og"] = {"proposed": {"og:title": None, "og:description": None, "og:image": None}, "why": f["title"]}
    return {"site": audit["url"], "generated_from": audit["audited_at"],
            "instructions": "Fill every `proposed: null` with final copy, then run `surfaceo fix apply`. "
                            "Schema entries must be complete JSON-LD objects built only from facts you know.",
            "changes": [{"url": u, **c} for u, c in changes.items()]}


def validate_plan(plan: dict) -> dict:
    """Return {"errors": [...], "skipped": [...]}. Errors block apply; empty proposals are skipped."""
    errs, skipped = [], []
    for ch in plan.get("changes", []):
        u = ch.get("url", "?")
        if not str(u).startswith(("http://", "https://")):
            errs.append(f"{u}: url must be absolute")
        for k in ch:
            if k != "url" and k not in ALLOWED_FIELDS:
                errs.append(f"{u}: unknown field '{k}'")
        for k, (lo, hi) in LIMITS.items():
            if k not in ch:
                continue
            v = (ch.get(k) or {}).get("proposed")
            if not v:
                skipped.append(f"{u}: {k} (no proposal)")
            elif not (lo - 10 <= len(v) <= hi + 10):
                errs.append(f"{u}: {k} length {len(v)} outside {lo}-{hi}")
        for img in (ch.get("image_alt") or {}).get("images", []):
            if not img.get("proposed"):
                skipped.append(f"{u}: alt for {img.get('src')} (no proposal)")
            elif len(img["proposed"]) > 150:
                errs.append(f"{u}: alt text over 150 chars for {img.get('src')}")
        if "schema" in ch:
            sch = (ch.get("schema") or {}).get("proposed")
            if not sch:
                skipped.append(f"{u}: schema (no proposal)")
            for obj in sch or []:
                if not isinstance(obj, dict) or "@type" not in obj:
                    errs.append(f"{u}: schema entry is not a JSON-LD object with @type")
        if "og" in ch:
            og = (ch.get("og") or {}).get("proposed") or {}
            if any(v in (None, "") for v in og.values()):
                skipped.append(f"{u}: og (incomplete)")
    return {"errors": errs, "skipped": skipped}


def ready(ch: dict, field: str):
    """Return the proposed value for a field if it is filled, else None."""
    v = (ch.get(field) or {}).get("proposed")
    if field == "og" and v and any(x in (None, "") for x in v.values()):
        return None
    return v or None


def save_plan(plan: dict, path: str) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(plan, fh, indent=2, ensure_ascii=False)


def load_plan(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)
