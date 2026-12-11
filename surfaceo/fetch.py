"""HTTP fetching with retries, size caps, redirect tracking and robots.txt respect."""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from urllib import robotparser
from urllib.parse import urljoin, urlparse

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from . import USER_AGENT

MAX_BYTES = 5_000_000
_CHARSET_RE = re.compile(rb"""<meta[^>]+charset=["']?([\w-]+)""", re.I)


def _detect_encoding(content_type: str, content: bytes) -> str:
    """Header charset, then <meta charset>, then UTF-8 (requests' ISO-8859-1 default garbles most modern pages)."""
    m = re.search(r"charset=([\w-]+)", content_type, re.I)
    if m:
        return m.group(1)
    m = _CHARSET_RE.search(content[:4096])
    if m:
        return m.group(1).decode("ascii", "ignore")
    return "utf-8"


@dataclass
class FetchResult:
    url: str
    final_url: str = ""
    status: int = 0
    headers: dict = field(default_factory=dict)
    text: str = ""
    elapsed: float = 0.0
    redirects: list = field(default_factory=list)  # [(status, url), ...]
    error: str = ""
    size: int = 0

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300 and not self.error

    @property
    def is_html(self) -> bool:
        return "html" in self.headers.get("content-type", "").lower()


class Fetcher:
    def __init__(self, timeout: float = 20, delay: float = 0.0, user_agent: str = USER_AGENT,
                 respect_robots: bool = True):
        self.timeout = timeout
        self.delay = delay
        self.respect_robots = respect_robots
        self.user_agent = user_agent
        self.session = requests.Session()
        retry = Retry(total=2, backoff_factor=0.5, status_forcelist=(429, 502, 503, 504),
                      allowed_methods=("GET", "HEAD"))
        adapter = HTTPAdapter(max_retries=retry, pool_maxsize=10)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        self.session.headers.update({
            "User-Agent": user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Encoding": "gzip, deflate",
        })
        self._robots: dict[str, robotparser.RobotFileParser | None] = {}
        self._last = 0.0
        self.calls = 0

    def _throttle(self) -> None:
        if self.delay:
            wait = self.delay - (time.time() - self._last)
            if wait > 0:
                time.sleep(wait)
        self._last = time.time()

    def get(self, url: str, allow_redirects: bool = True) -> FetchResult:
        self._throttle()
        self.calls += 1
        res = FetchResult(url=url)
        start = time.time()
        try:
            r = self.session.get(url, timeout=self.timeout, allow_redirects=allow_redirects, stream=True)
            content = b""
            for chunk in r.iter_content(65536):
                content += chunk
                if len(content) > MAX_BYTES:
                    break
            res.elapsed = round(time.time() - start, 3)
            res.status = r.status_code
            res.final_url = r.url
            res.headers = {k.lower(): v for k, v in r.headers.items()}
            res.redirects = [(h.status_code, h.url) for h in r.history]
            res.size = len(content)
            enc = _detect_encoding(res.headers.get("content-type", ""), content)
            try:
                res.text = content.decode(enc, errors="replace")
            except LookupError:
                res.text = content.decode("utf-8", errors="replace")
        except requests.RequestException as e:
            res.elapsed = round(time.time() - start, 3)
            res.error = f"{type(e).__name__}: {e}"[:300]
        return res

    def head_status(self, url: str) -> int:
        """Cheap status check for link validation; falls back to GET when HEAD is refused."""
        self._throttle()
        self.calls += 1
        try:
            r = self.session.head(url, timeout=self.timeout, allow_redirects=True)
            if r.status_code in (403, 405, 501):
                r = self.session.get(url, timeout=self.timeout, allow_redirects=True, stream=True)
                r.close()
            return r.status_code
        except requests.RequestException:
            return 0

    def robots_for(self, url: str) -> robotparser.RobotFileParser | None:
        p = urlparse(url)
        base = f"{p.scheme}://{p.netloc}"
        if base not in self._robots:
            rp = robotparser.RobotFileParser()
            res = self.get(urljoin(base, "/robots.txt"))
            if res.ok:
                rp.parse(res.text.splitlines())
                self._robots[base] = rp
            else:
                self._robots[base] = None
        return self._robots[base]

    def allowed(self, url: str) -> bool:
        if not self.respect_robots:
            return True
        rp = self.robots_for(url)
        if rp is None:
            return True
        # robotparser falls back to the "*" group when no group names our bot.
        return rp.can_fetch(self.user_agent, url)
