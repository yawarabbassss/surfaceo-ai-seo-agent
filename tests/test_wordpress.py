"""WordPress fix flow against an in-memory fake of the REST API."""
import json

from surfaceo.fix import wordpress


class FakeWP(wordpress.WP):
    def __init__(self, connector=True):
        self.site = "https://shop.test"
        self.connector = connector
        self.posts = {("pages", 7): {"id": 7, "link": "https://shop.test/services/", "meta": {"_surfaceo_description": ""},
                                     "content": {"raw": '<p>x</p><img src="https://shop.test/wp-content/uploads/van-300x200.jpg">'}}}
        self.media = {11: {"id": 11, "source_url": "https://shop.test/wp-content/uploads/van.jpg", "alt_text": ""}}
        self.writes = []

    def connector_active(self):
        return self.connector

    def find_post(self, url):
        for (kind, pid), p in self.posts.items():
            if p["link"] == url:
                return kind, p
        return None

    def find_media(self, src):
        return self.media[11] if "van" in src else None

    def _post(self, path, body):
        self.writes.append((path, body))
        return {}


PLAN = {"site": "https://shop.test", "changes": [{
    "url": "https://shop.test/services/",
    "meta_description": {"proposed": "Fast, licensed plumbing services in Austin: leaks, drains and water heaters with upfront pricing. Book online in minutes."},
    "schema": {"proposed": [{"@context": "https://schema.org", "@type": "Service", "name": "Plumbing"}]},
    "image_alt": {"images": [{"src": "https://shop.test/wp-content/uploads/van-300x200.jpg", "proposed": "Service van"}]},
    "lang": {"proposed": "en"},
}]}


def test_dry_run_writes_nothing(tmp_path):
    wp = FakeWP()
    res = wordpress.apply_plan(PLAN, "https://shop.test", apply=False, data_dir=str(tmp_path), wp=wp)
    assert res["mode"] == "dry-run" and res["changes"] and not wp.writes
    assert any("theme" in m for m in res["manual"])  # lang is theme-level


def test_apply_and_rollback(tmp_path):
    wp = FakeWP()
    res = wordpress.apply_plan(PLAN, "https://shop.test", apply=True, data_dir=str(tmp_path), wp=wp)
    paths = [p for p, _ in wp.writes]
    assert "/pages/7" in paths and "/media/11" in paths
    meta = next(b for p, b in wp.writes if "meta" in b)["meta"]
    assert json.loads(meta["_surfaceo_schema"])[0]["@type"] == "Service"
    content = next(b for p, b in wp.writes if "content" in b)["content"]
    assert 'alt="Service van"' in content
    wp.writes.clear()
    wordpress.rollback(res["backup"], wp=wp)
    assert any(b.get("alt_text") == "" for _, b in wp.writes)
    assert any("content" in b and "Service van" not in b["content"] for _, b in wp.writes)


def test_without_connector_meta_is_manual(tmp_path):
    wp = FakeWP(connector=False)
    res = wordpress.apply_plan(PLAN, "https://shop.test", apply=True, data_dir=str(tmp_path), wp=wp)
    assert any("surfaceo-connector" in m for m in res["manual"])
    assert all("meta" not in b for _, b in wp.writes)
