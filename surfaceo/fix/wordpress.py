"""Apply a fix plan to WordPress through the REST API.

Needs:
  * An Application Password (Users → Profile → Application Passwords) in env
    SURFACEO_WP_USER and SURFACEO_WP_APP_PASSWORD.
  * The small `surfaceo-connector` WordPress plugin (wordpress/surfaceo-connector) for SEO title,
    meta description, canonical, Open Graph and JSON-LD. It syncs to Yoast SEO or Rank Math when
    either is active and outputs the tags itself when neither is.
Image alt text works with core WordPress alone (media library + the img tags in post content).
Every write is backed up first so `surfaceo fix rollback` can restore it.
"""
from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from urllib.parse import urlparse

import requests

from .. import USER_AGENT
from .plan import ready

META = {"title": "_surfaceo_title", "meta_description": "_surfaceo_description", "canonical": "_surfaceo_canonical",
        "schema": "_surfaceo_schema", "og": "_surfaceo_og"}


class WP:
    def __init__(self, site: str, user: str | None = None, app_password: str | None = None, timeout: int = 30):
        self.site = site.rstrip("/")
        self.api = self.site + "/wp-json/wp/v2"
        user = user or os.getenv("SURFACEO_WP_USER")
        pw = app_password or os.getenv("SURFACEO_WP_APP_PASSWORD")
        if not user or not pw:
            raise RuntimeError("Set SURFACEO_WP_USER and SURFACEO_WP_APP_PASSWORD (a WordPress Application Password).")
        self.s = requests.Session()
        self.s.auth = (user, pw.replace(" ", ""))
        self.s.headers["User-Agent"] = USER_AGENT
        self.timeout = timeout

    def _get(self, path: str, **params):
        r = self.s.get(self.api + path, params=params, timeout=self.timeout)
        r.raise_for_status()
        return r.json()

    def _post(self, path: str, body: dict):
        r = self.s.post(self.api + path, json=body, timeout=self.timeout)
        if r.status_code >= 400:
            raise RuntimeError(f"WordPress {r.status_code} on {path}: {r.text[:300]}")
        return r.json()

    def connector_active(self) -> bool:
        r = self.s.get(self.site + "/wp-json/surfaceo/v1/status", timeout=self.timeout)
        return r.status_code == 200

    def find_post(self, url: str) -> tuple[str, dict] | None:
        path = urlparse(url).path.strip("/")
        if not path:
            try:
                front = self._get("/settings").get("page_on_front")
            except requests.HTTPError:
                front = 0
            if front:
                return "pages", self._get(f"/pages/{front}", context="edit")
            return None
        slug = path.split("/")[-1]
        for kind in ("pages", "posts"):
            items = self._get(f"/{kind}", slug=slug, context="edit", status="publish,private,draft")
            for it in items:
                if urlparse(it.get("link", "")).path.strip("/") == path:
                    return kind, it
            if len(items) == 1:
                return kind, items[0]
        return None

    def find_media(self, src: str) -> dict | None:
        fname = urlparse(src).path.rsplit("/", 1)[-1]
        stem = re.sub(r"-\d+x\d+(?=\.\w+$)", "", fname).rsplit(".", 1)[0]
        for m in self._get("/media", search=stem, per_page=20, context="edit"):
            if stem in m.get("source_url", ""):
                return m
        return None


def _set_img_alt(content: str, src: str, alt: str) -> str:
    name = re.escape(urlparse(src).path.rsplit("/", 1)[-1])
    rx = re.compile(r"<img\b[^>]*src=[\"'][^\"']*" + name + r"[\"'][^>]*>", re.I)

    def fix(m):
        tag = m.group(0)
        if re.search(r"\balt=([\"'])\s*\S", tag):
            return tag
        tag = re.sub(r"\s+alt=([\"'])\s*\1", "", tag)
        return tag.replace("<img", f'<img alt="{alt.replace(chr(34), "&quot;")}"', 1)

    return rx.sub(fix, content)


def apply_plan(plan: dict, site: str, apply: bool = False, data_dir: str = ".surfaceo", wp: WP | None = None) -> dict:
    wp = wp or WP(site)
    has_connector = wp.connector_active()
    log, backups, manual = [], [], []
    for ch in plan.get("changes", []):
        url = ch["url"]
        found = wp.find_post(url)
        meta_updates = {}
        for field, key in META.items():
            v = ready(ch, field)
            if v is None:
                continue
            if not has_connector:
                manual.append(f"{url}: {field} needs the surfaceo-connector plugin")
                continue
            meta_updates[key] = json.dumps(v, ensure_ascii=False) if field in ("schema", "og") else v
        for field in ("lang", "viewport"):
            if ready(ch, field):
                manual.append(f"{url}: {field} is set by the theme (header.php / theme settings) — change it there")
        if found is None:
            if meta_updates or ch.get("image_alt"):
                manual.append(f"{url}: could not match a WordPress post/page (archive or custom route?)")
            continue
        kind, post = found
        pid = post["id"]
        if meta_updates:
            prev = {k: (post.get("meta") or {}).get(k, "") for k in meta_updates}
            backups.append({"type": "meta", "kind": kind, "id": pid, "meta": prev})
            log.append({"url": url, "post": f"{kind}/{pid}", "meta": list(meta_updates)})
            if apply:
                wp._post(f"/{kind}/{pid}", {"meta": meta_updates})
        imgs = [i for i in (ch.get("image_alt") or {}).get("images", []) if i.get("proposed")]
        if imgs:
            raw = (post.get("content") or {}).get("raw")
            if raw is not None:
                new = raw
                for i in imgs:
                    new = _set_img_alt(new, i["src"], i["proposed"])
                if new != raw:
                    backups.append({"type": "content", "kind": kind, "id": pid, "content": raw})
                    log.append({"url": url, "post": f"{kind}/{pid}", "content": "img alt"})
                    if apply:
                        wp._post(f"/{kind}/{pid}", {"content": new})
            for i in imgs:
                m = wp.find_media(i["src"])
                if m and not (m.get("alt_text") or "").strip():
                    backups.append({"type": "media", "id": m["id"], "alt_text": m.get("alt_text", "")})
                    log.append({"url": url, "media": m["id"], "alt_text": i["proposed"]})
                    if apply:
                        wp._post(f"/media/{m['id']}", {"alt_text": i["proposed"]})
    out = {"mode": "applied" if apply else "dry-run", "connector": has_connector, "changes": log, "manual": manual}
    if apply and backups:
        p = Path(data_dir) / "backups"
        p.mkdir(parents=True, exist_ok=True)
        f = p / f"wp-{time.strftime('%Y%m%d-%H%M%S')}.json"
        f.write_text(json.dumps({"site": site, "backups": backups}, indent=2, ensure_ascii=False))
        out["backup"] = str(f)
    return out


def rollback(backup_file: str, wp: WP | None = None) -> dict:
    data = json.loads(Path(backup_file).read_text(encoding="utf-8"))
    wp = wp or WP(data["site"])
    done = []
    for b in reversed(data["backups"]):
        if b["type"] == "meta":
            wp._post(f"/{b['kind']}/{b['id']}", {"meta": b["meta"]})
        elif b["type"] == "content":
            wp._post(f"/{b['kind']}/{b['id']}", {"content": b["content"]})
        elif b["type"] == "media":
            wp._post(f"/media/{b['id']}", {"alt_text": b["alt_text"]})
        done.append(f"{b['type']}:{b['id']}")
    return {"restored": done}
