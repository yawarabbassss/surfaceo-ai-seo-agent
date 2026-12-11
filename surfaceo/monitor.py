"""Snapshots and regression diffs — run on a schedule or after every deploy (CI)."""
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urlparse


def _dir(data_dir: str, url: str) -> Path:
    host = urlparse(url if "://" in url else "https://" + url).netloc.lower().removeprefix("www.")
    d = Path(data_dir) / "snapshots" / re.sub(r"[^a-z0-9.-]", "_", host)
    d.mkdir(parents=True, exist_ok=True)
    return d


def save_snapshot(audit: dict, data_dir: str = ".surfaceo") -> str:
    d = _dir(data_dir, audit["url"])
    f = d / (audit["audited_at"][:19].replace(":", "") + ".json")
    f.write_text(json.dumps(audit, indent=2, ensure_ascii=False))
    return str(f)


def snapshots(url: str, data_dir: str = ".surfaceo") -> list[Path]:
    return sorted(_dir(data_dir, url).glob("*.json"))


def _keys(audit: dict) -> dict:
    return {(f["id"], f["url"], f["title"]): f for f in audit["findings"]}


def diff(old: dict, new: dict) -> dict:
    ok, nk = _keys(old), _keys(new)
    new_issues = [nk[k] for k in nk.keys() - ok.keys()]
    resolved = [ok[k] for k in ok.keys() - nk.keys()]
    sev = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
    new_issues.sort(key=lambda f: sev[f["severity"]])
    score_change = {c: new["scores"]["categories"].get(c, 0) - v for c, v in old["scores"]["categories"].items()
                    if c in new["scores"]["categories"]}
    return {
        "from": old["audited_at"], "to": new["audited_at"],
        "overall_change": new["scores"]["overall"] - old["scores"]["overall"],
        "category_change": score_change,
        "new_issues": new_issues, "resolved": resolved,
        "regressions": [f for f in new_issues if f["severity"] in ("critical", "high")],
    }


def diff_latest(url: str, data_dir: str = ".surfaceo") -> dict | None:
    s = snapshots(url, data_dir)
    if len(s) < 2:
        return None
    return diff(json.loads(s[-2].read_text()), json.loads(s[-1].read_text()))


def to_markdown(d: dict) -> str:
    L = [f"# Surfaceo monitoring: {d['from'][:10]} → {d['to'][:10]}", "",
         f"Overall score change: {d['overall_change']:+d}", ""]
    if d["regressions"]:
        L += ["## Regressions (critical/high)", ""] + [f"- **{f['title']}** — {f['url']}" for f in d["regressions"]] + [""]
    if d["new_issues"]:
        L += [f"## New issues ({len(d['new_issues'])})", ""] + [f"- [{f['severity']}] {f['title']} — {f['url']}" for f in d["new_issues"][:40]] + [""]
    if d["resolved"]:
        L += [f"## Resolved ({len(d['resolved'])})", ""] + [f"- {f['title']} — {f['url']}" for f in d["resolved"][:40]]
    return "\n".join(L)
