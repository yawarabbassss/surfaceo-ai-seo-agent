"""Project config: white-label branding, clients (agency mode) and API budgets.

Looked up in this order: --config path, ./surfaceo.config.json, ~/.surfaceo/config.json.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

DEFAULTS = {
    "branding": {
        "agency_name": "Surfaceo",
        "logo_url": "",
        "website": "",
        "contact_email": "",
        "primary_color": "#0F3D2E",
        "accent_color": "#1DBF73",
        "light_color": "#D1FAE5",
        "footer_note": "Generated with Surfaceo — open-source AI SEO, GEO & AEO agent.",
    },
    "clients": {},  # "slug": {"url": "...", "business": {...}, "competitors": [...], "prompts": [...]}
    "budget": {"max_api_calls_per_run": 60},
    "data_dir": ".surfaceo",
}


def _merge(a: dict, b: dict) -> dict:
    out = dict(a)
    for k, v in b.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load(path: str | None = None) -> dict:
    candidates = [path] if path else ["surfaceo.config.json", str(Path.home() / ".surfaceo" / "config.json")]
    for c in candidates:
        if c and os.path.exists(c):
            with open(c, encoding="utf-8") as fh:
                return _merge(DEFAULTS, json.load(fh))
    return json.loads(json.dumps(DEFAULTS))


def data_dir(cfg: dict) -> Path:
    p = Path(os.getenv("SURFACEO_DATA_DIR") or cfg.get("data_dir", ".surfaceo"))
    p.mkdir(parents=True, exist_ok=True)
    return p


class Budget:
    """Hard cap on paid/rate-limited API calls in one run (AI engines, PageSpeed)."""

    def __init__(self, max_calls: int):
        self.max_calls = max_calls
        self.used = 0

    def take(self, n: int = 1) -> bool:
        if self.used + n > self.max_calls:
            return False
        self.used += n
        return True
