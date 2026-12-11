"""AI visibility tracker: ask AI engines your buyers' questions, record whether you're mentioned or cited.

Engines (each optional, enabled by its env key):
  perplexity  PERPLEXITY_API_KEY  (web-grounded, returns citations)
  openai      OPENAI_API_KEY      (Responses API with web_search tool)
  gemini      GEMINI_API_KEY      (Google Search grounding)
Model names are configurable via SURFACEO_<ENGINE>_MODEL because vendors rename models often.

Results are stored as dated JSON under <data_dir>/visibility/<brand>/ so runs can be compared over time.
"""
from __future__ import annotations

import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests

from .config import Budget

DEFAULT_MODELS = {"perplexity": "sonar", "openai": "gpt-4.1-mini", "gemini": "gemini-2.5-flash"}
KEYS = {"perplexity": "PERPLEXITY_API_KEY", "openai": "OPENAI_API_KEY", "gemini": "GEMINI_API_KEY"}


def _model(engine: str) -> str:
    return os.getenv(f"SURFACEO_{engine.upper()}_MODEL", DEFAULT_MODELS[engine])


def available_engines() -> list[str]:
    return [e for e, k in KEYS.items() if os.getenv(k)]


def ask_perplexity(prompt: str, timeout: int = 60) -> dict:
    r = requests.post("https://api.perplexity.ai/chat/completions", timeout=timeout,
                      headers={"Authorization": f"Bearer {os.environ['PERPLEXITY_API_KEY']}"},
                      json={"model": _model("perplexity"), "messages": [{"role": "user", "content": prompt}]})
    r.raise_for_status()
    d = r.json()
    cites = list(d.get("citations") or [])
    cites += [s.get("url") for s in d.get("search_results") or [] if s.get("url") and s.get("url") not in cites]
    return {"text": d["choices"][0]["message"]["content"], "citations": cites}


def ask_openai(prompt: str, timeout: int = 90) -> dict:
    r = requests.post("https://api.openai.com/v1/responses", timeout=timeout,
                      headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"},
                      json={"model": _model("openai"), "input": prompt, "tools": [{"type": "web_search"}]})
    r.raise_for_status()
    d = r.json()
    text, cites = "", []
    for item in d.get("output", []):
        for c in item.get("content", []) or []:
            if c.get("type") == "output_text":
                text += c.get("text", "")
                for a in c.get("annotations", []) or []:
                    if a.get("url"):
                        cites.append(a["url"])
    return {"text": text, "citations": cites}


def ask_gemini(prompt: str, timeout: int = 90) -> dict:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{_model('gemini')}:generateContent"
    r = requests.post(url, timeout=timeout, headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
                      json={"contents": [{"parts": [{"text": prompt}]}], "tools": [{"google_search": {}}]})
    r.raise_for_status()
    d = r.json()
    cand = (d.get("candidates") or [{}])[0]
    text = "".join(p.get("text", "") for p in (cand.get("content") or {}).get("parts", []))
    chunks = (cand.get("groundingMetadata") or {}).get("groundingChunks") or []
    # Gemini returns redirect URLs; the chunk title holds the source domain.
    cites = [(c.get("web") or {}).get("title") or (c.get("web") or {}).get("uri") for c in chunks]
    return {"text": text, "citations": [c for c in cites if c]}


ASK = {"perplexity": ask_perplexity, "openai": ask_openai, "gemini": ask_gemini}


def _host(u: str) -> str:
    h = urlparse(u if "://" in u else "https://" + u).netloc.lower()
    return h.removeprefix("www.")


def analyse_answer(answer: dict, brand: str, domain: str, competitors: list[dict]) -> dict:
    text = answer.get("text", "")
    low = text.lower()
    dom = _host(domain)
    names = [brand] + [n for n in (brand.replace(" ", ""),) if n != brand]
    pos = min([low.find(n.lower()) for n in names if low.find(n.lower()) >= 0] or [-1])
    cited_hosts = [_host(c) for c in answer.get("citations", [])]
    comp = {}
    for c in competitors:
        cname, cdom = c.get("name", ""), _host(c.get("domain", "")) if c.get("domain") else ""
        comp[cname or cdom] = {
            "mentioned": bool(cname) and cname.lower() in low,
            "cited": bool(cdom) and any(h == cdom or h.endswith("." + cdom) for h in cited_hosts),
        }
    return {
        "mentioned": pos >= 0,
        "mention_position": round(pos / max(len(text), 1), 2) if pos >= 0 else None,  # 0 = first words
        "cited": any(h == dom or h.endswith("." + dom) for h in cited_hosts),
        "citations": answer.get("citations", [])[:15],
        "competitors": comp,
        "answer_excerpt": re.sub(r"\s+", " ", text)[:600],
    }


def run(brand: str, domain: str, prompts: list[str], competitors: list[dict] | None = None,
        engines: list[str] | None = None, data_dir: str = ".surfaceo", max_calls: int = 60, delay: float = 1.0) -> dict:
    competitors = competitors or []
    engines = engines or available_engines()
    if not engines:
        raise RuntimeError("No AI engine keys found. Set PERPLEXITY_API_KEY, OPENAI_API_KEY and/or GEMINI_API_KEY.")
    budget = Budget(max_calls)
    rows, errors, skipped = [], [], 0
    for p in prompts:
        for e in engines:
            if not budget.take():
                skipped += 1
                continue
            try:
                ans = ASK[e](p)
                rows.append({"prompt": p, "engine": e, "model": _model(e), **analyse_answer(ans, brand, domain, competitors)})
            except Exception as ex:  # one failing engine must not lose the whole run
                errors.append({"prompt": p, "engine": e, "error": str(ex)[:300]})
            time.sleep(delay)
    result = {"brand": brand, "domain": domain, "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "engines": engines, "results": rows, "errors": errors, "skipped_for_budget": skipped,
              "summary": summarise(rows, competitors)}
    out = Path(data_dir) / "visibility" / re.sub(r"[^a-z0-9]+", "-", brand.lower()).strip("-")
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{result['run_at'][:19].replace(':', '')}.json").write_text(json.dumps(result, indent=2, ensure_ascii=False))
    prev = history(brand, data_dir)
    if len(prev) >= 2:
        result["change_vs_previous"] = compare(prev[-2]["summary"], result["summary"])
    return result


def summarise(rows: list[dict], competitors: list[dict]) -> dict:
    n = len(rows) or 1
    by_engine: dict = {}
    for r in rows:
        e = by_engine.setdefault(r["engine"], {"answers": 0, "mentioned": 0, "cited": 0})
        e["answers"] += 1
        e["mentioned"] += r["mentioned"]
        e["cited"] += r["cited"]
    sov = {"you": sum(r["mentioned"] for r in rows)}
    for c in competitors:
        k = c.get("name") or c.get("domain")
        sov[k] = sum(1 for r in rows if r["competitors"].get(k, {}).get("mentioned"))
    total_mentions = sum(sov.values()) or 1
    top_sources: dict = {}
    for r in rows:
        for c in r["citations"]:
            h = _host(c)
            top_sources[h] = top_sources.get(h, 0) + 1
    return {
        "answers": len(rows),
        "mention_rate": round(sum(r["mentioned"] for r in rows) / n, 3),
        "citation_rate": round(sum(r["cited"] for r in rows) / n, 3),
        "by_engine": by_engine,
        "share_of_voice": {k: round(v / total_mentions, 3) for k, v in sov.items()},
        "prompts_missing_you": sorted({r["prompt"] for r in rows if not r["mentioned"]}),
        "top_cited_sources": dict(sorted(top_sources.items(), key=lambda x: -x[1])[:15]),
    }


def history(brand: str, data_dir: str = ".surfaceo") -> list[dict]:
    d = Path(data_dir) / "visibility" / re.sub(r"[^a-z0-9]+", "-", brand.lower()).strip("-")
    if not d.exists():
        return []
    return [json.loads(f.read_text()) for f in sorted(d.glob("*.json"))]


def compare(old: dict, new: dict) -> dict:
    return {
        "mention_rate": round(new["mention_rate"] - old["mention_rate"], 3),
        "citation_rate": round(new["citation_rate"] - old["citation_rate"], 3),
        "newly_missing": sorted(set(new["prompts_missing_you"]) - set(old["prompts_missing_you"])),
        "newly_won": sorted(set(old["prompts_missing_you"]) - set(new["prompts_missing_you"])),
    }
