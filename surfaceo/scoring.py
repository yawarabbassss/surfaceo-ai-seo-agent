"""Category and overall scores. Transparent: score = 100 - weighted penalties, with diminishing returns per issue type."""
from __future__ import annotations

import math
from collections import defaultdict

from .findings import CATEGORIES, SEVERITY_WEIGHT, Finding

CATEGORY_WEIGHT = {"technical": 0.22, "onpage": 0.16, "schema": 0.10, "content": 0.12,
                   "geo": 0.16, "aeo": 0.08, "local": 0.08, "performance": 0.08}


def score(findings: list[Finding], categories_run: list[str]) -> dict:
    by_type = defaultdict(int)
    penalty = defaultdict(float)
    for f in findings:
        by_type[(f.category, f.id, f.severity)] += 1
    for (cat, _id, sev), n in by_type.items():
        # first occurrence full weight, repeats add log-scaled weight (site-wide problems count, but don't zero the score)
        penalty[cat] += SEVERITY_WEIGHT[sev] * (1 + math.log(n, 2) * 0.5)
    cats = {}
    for c in CATEGORIES:
        if c in categories_run:
            cats[c] = max(0, round(100 - penalty[c]))
    total_w = sum(CATEGORY_WEIGHT[c] for c in cats) or 1
    overall = round(sum(cats[c] * CATEGORY_WEIGHT[c] for c in cats) / total_w)
    return {"overall": overall, "categories": cats, "grade": grade(overall)}


def grade(s: int) -> str:
    return "A" if s >= 90 else "B" if s >= 80 else "C" if s >= 65 else "D" if s >= 50 else "F"
