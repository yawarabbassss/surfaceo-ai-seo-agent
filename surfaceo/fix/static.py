"""Apply a fix plan to static HTML files in a local folder or repo checkout. Writes a unified diff and backups."""
from __future__ import annotations

import difflib
import html
import json
import re
import shutil
import time
from pathlib import Path
from urllib.parse import urlparse

from .plan import ready


def url_to_file(root: Path, url: str) -> Path | None:
    path = urlparse(url).path or "/"
    cands = []
    if path.endswith("/"):
        cands = [root / path.lstrip("/") / "index.html"]
    else:
        p = path.lstrip("/")
        cands = [root / p, root / f"{p}.html", root / p / "index.html"]
    for c in cands:
        if c.is_file():
            return c
    return None


def _attr(s: str) -> str:
    return html.escape(s, quote=True)


def _set_head_tag(doc: str, pattern: str, tag: str) -> str:
    rx = re.compile(pattern, re.I | re.S)
    if rx.search(doc):
        return rx.sub(lambda _m: tag, doc, count=1)
    m = re.search(r"</head\s*>", doc, re.I)
    if not m:
        return doc
    return doc[: m.start()] + f"  {tag}\n" + doc[m.start():]


def apply_to_html(doc: str, ch: dict) -> str:
    v = ready(ch, "title")
    if v:
        doc = _set_head_tag(doc, r"<title[^>]*>.*?</title\s*>", f"<title>{html.escape(v)}</title>")
    v = ready(ch, "meta_description")
    if v:
        doc = _set_head_tag(doc, r"<meta\s+[^>]*name=[\"']description[\"'][^>]*>",
                            f'<meta name="description" content="{_attr(v)}">')
    v = ready(ch, "canonical")
    if v:
        doc = _set_head_tag(doc, r"<link\s+[^>]*rel=[\"']canonical[\"'][^>]*>", f'<link rel="canonical" href="{_attr(v)}">')
    v = ready(ch, "viewport")
    if v:
        doc = _set_head_tag(doc, r"<meta\s+[^>]*name=[\"']viewport[\"'][^>]*>", f'<meta name="viewport" content="{_attr(v)}">')
    v = ready(ch, "lang")
    if v:
        if re.search(r"<html\b[^>]*\blang=", doc, re.I):
            doc = re.sub(r"(<html\b[^>]*\blang=)([\"'])[^\"']*\2", lambda m: f'{m.group(1)}"{_attr(v)}"', doc, count=1, flags=re.I)
        else:
            doc = re.sub(r"<html\b", f'<html lang="{_attr(v)}"', doc, count=1, flags=re.I)
    og = ready(ch, "og")
    if og:
        for k, val in og.items():
            doc = _set_head_tag(doc, rf"<meta\s+[^>]*property=[\"']{re.escape(k)}[\"'][^>]*>",
                                f'<meta property="{_attr(k)}" content="{_attr(val)}">')
    for obj in ready(ch, "schema") or []:
        block = '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace("</", "<\\/") + "</script>"
        t = obj.get("@type")
        if isinstance(t, str) and re.search(r'"@type"\s*:\s*"' + re.escape(t) + '"', doc):
            continue  # same type already present; don't duplicate
        doc = _set_head_tag(doc, r"(?!x)x", block)
    for img in (ch.get("image_alt") or {}).get("images", []):
        alt = img.get("proposed")
        src = img.get("src")
        if not alt or not src:
            continue
        name = re.escape(urlparse(src).path.rsplit("/", 1)[-1])
        if not name:
            continue
        rx = re.compile(r"<img\b[^>]*src=[\"'][^\"']*" + name + r"[\"'][^>]*>", re.I)

        def put_alt(m):
            tag = m.group(0)
            if re.search(r"\balt=([\"'])\s*\S", tag):
                return tag  # never overwrite an existing non-empty alt
            tag = re.sub(r"\s+alt=([\"'])\s*\1", "", tag)
            return re.sub(r"<img\b", f'<img alt="{_attr(alt)}"', tag, count=1)

        doc = rx.sub(put_alt, doc)
    return doc


def apply_plan(plan: dict, root: str, apply: bool = False, data_dir: str = ".surfaceo") -> dict:
    rootp = Path(root)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup_dir = Path(data_dir) / "backups" / stamp
    diffs, missing, changed = [], [], []
    for ch in plan.get("changes", []):
        f = url_to_file(rootp, ch["url"])
        if f is None:
            missing.append(ch["url"])
            continue
        before = f.read_text(encoding="utf-8", errors="replace")
        after = apply_to_html(before, ch)
        if after == before:
            continue
        rel = f.relative_to(rootp).as_posix()
        diffs.append("".join(difflib.unified_diff(before.splitlines(True), after.splitlines(True), f"a/{rel}", f"b/{rel}")))
        changed.append(rel)
        if apply:
            dest = backup_dir / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dest)
            f.write_text(after, encoding="utf-8")
    diff_text = "\n".join(diffs)
    out = {"mode": "applied" if apply else "dry-run", "changed_files": changed, "unmatched_urls": missing}
    if apply and changed:
        (backup_dir / "manifest.json").write_text(json.dumps({"root": str(rootp.resolve()), "files": changed}, indent=2))
        out["backup"] = str(backup_dir)
    Path(data_dir).mkdir(parents=True, exist_ok=True)
    diff_path = Path(data_dir) / f"fix-{stamp}.diff"
    diff_path.write_text(diff_text, encoding="utf-8")
    out["diff"] = str(diff_path)
    return out


def rollback(backup: str) -> dict:
    b = Path(backup)
    man = json.loads((b / "manifest.json").read_text())
    root = Path(man["root"])
    for rel in man["files"]:
        shutil.copy2(b / rel, root / rel)
    return {"restored": man["files"], "root": str(root)}
