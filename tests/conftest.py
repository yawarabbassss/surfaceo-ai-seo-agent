"""Serve fixture sites on a local HTTP server. Pages without a fixture file get a generic good page."""
from __future__ import annotations

import functools
import http.server
import os
import shutil
import socketserver
import threading
from pathlib import Path

import pytest

FIX = Path(__file__).parent / "fixtures"

GENERIC = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | Acme Plumbing Austin</title>
<meta name="description" content="{title} from Acme Plumbing, licensed plumbers serving Austin and Round Rock with same-day service and upfront pricing. Call today.">
<link rel="canonical" href="{base}{path}">
<meta property="og:title" content="{title}"><meta property="og:image" content="{base}/img/van.jpg">
<script type="application/ld+json">{{"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{{"@type":"ListItem","position":1,"name":"Home","item":"{base}/"}}]}}</script>
</head><body><h1>{title}</h1>
<p>Acme Plumbing has repaired more than 4,000 water heaters in Austin since 2009, with most jobs finished the same day and a 2 year labour warranty.</p>
<h2>What does {title} cost?</h2><p>Most jobs cost between $150 and $450 depending on parts, access and the age of the system, and we always quote before starting any work.</p>
<ul><li>Licensed</li><li>Insured</li></ul>
{body}
<a href="/">Home</a> <a href="/about/">About us</a> <a href="/contact/">Contact</a>
</body></html>"""


class Handler(http.server.SimpleHTTPRequestHandler):
    base = ""

    def log_message(self, *a):
        pass

    def do_GET(self):
        path = self.path.split("?")[0]
        local = Path(self.directory) / path.lstrip("/")
        if path.endswith("/"):
            local = local / "index.html"
        if local.is_file():
            data = local.read_bytes().replace(b"{{BASE}}", self.base.encode())
            ctype = "text/plain" if local.suffix == ".txt" else "application/xml" if local.suffix == ".xml" else "text/html; charset=utf-8"
            if local.suffix in (".jpg", ".png"):
                ctype = "image/jpeg"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.end_headers()
            self.wfile.write(data)
            return
        if self.directory.endswith("good_site") and path.endswith("/") and path.count("/") <= 3:
            title = path.strip("/").split("/")[-1].replace("-", " ").title() or "Home"
            body = "<p>" + ("Our plumbers handle repairs and installations across Austin. " * 30) + "</p>"
            html = GENERIC.format(title=title, base=self.base, path=path, body=body).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html)
            return
        self.send_response(404)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b"<html><body>Not found</body></html>")

    def do_HEAD(self):
        self.do_GET()


def _serve(directory: str):
    class H(Handler):
        pass
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(H, directory=directory))
    httpd.daemon_threads = True
    H.base = f"http://127.0.0.1:{httpd.server_address[1]}"
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, H.base


@pytest.fixture(scope="session")
def bad_site():
    httpd, base = _serve(str(FIX / "bad_site"))
    yield base
    httpd.shutdown()


@pytest.fixture(scope="session")
def good_site():
    httpd, base = _serve(str(FIX / "good_site"))
    yield base
    httpd.shutdown()


@pytest.fixture()
def tmp_site(tmp_path):
    dst = tmp_path / "site"
    shutil.copytree(FIX / "bad_site", dst)
    return dst
