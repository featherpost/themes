#!/usr/bin/env python3
"""Security checks of the pages a theme really renders.

Usage: scripts/check_rendered.py THEME [...]

Starts `fpost-theme dev` on a free local port and reads every sample page, in
both languages, with every choice of every option, and for a reader who chose
the light or the dark page. This finds an address the
template puts together from pieces, which the source check cannot see.
FPOST_THEME names another fpost-theme binary.
"""

import http.client
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path
from urllib.parse import urlencode

import check_security

PAGES = ["/", "/page/2", "/posts/mot-ngay", "/posts/kitchen-sink", "/posts/trang-html", "/preview/42", "/about",
         "/about-html", "/about-preview", "/tags", "/tags/ha-noi", "/search", "/search?q=ha+noi", "/missing"]
SAMPLE_HOSTS = ("blog.example.com", "pages.example.com")
# The kit's sample posts hold these: videos, a picture, and the HTML post's frame.
POST_HOSTS = {"/posts/kitchen-sink": ("example.com", "player.vimeo.com", "www.youtube-nocookie.com")}
FRAMES = ("/posts/kitchen-sink", "/posts/trang-html", "/about-html")
CANARY = "fpx\"'><i id=fpx>;}fpx{"


def option_sets(options):
    """The defaults, then each other choice of each option on its own."""
    base = {o["key"]: CANARY if o["type"] == "text" else o["default"] for o in options}
    sets = [base]
    for o in options:
        others = []
        if o["type"] == "select":
            others = [c["value"] for c in o["choices"] if c["value"] != o["default"]]
        elif o["type"] == "boolean":
            others = [not o["default"]]
        sets += [{**base, o["key"]: v} for v in others]
    return sets


def page_problems(path, html):
    page = check_security.parse(html, hosts=SAMPLE_HOSTS + POST_HOSTS.get(path, ()), frames=path in FRAMES)
    problems = [m for _, m in page.problems]
    if re.search(r"<i\s+id=fpx", html):
        problems.append("a text option is printed without escaping")
    if any("fpx" in css for css in re.findall(r"<style\b[^>]*>(.*?)</style", html, re.S | re.I)):
        problems.append("a text option is printed inside <style>")
    return problems


def check(root, kit, name):
    options = tomllib.loads((root / "themes" / name / "theme.toml").read_text(encoding="utf-8")).get("options", [])
    server = subprocess.Popen([kit, "dev", f"themes/{name}", "--bind", "127.0.0.1:0"], cwd=root, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        m = re.search(r"http://(127\.0\.0\.1:\d+)/", server.stdout.readline())
        if not m:
            return [f"themes/{name}: fpost-theme dev did not start"], 0
        connection = http.client.HTTPConnection(m.group(1), timeout=20)

        def get(path):
            connection.request("GET", path)
            response = connection.getresponse()
            return response.status, response.read().decode("utf-8")

        errors, count = {}, 0
        sets = option_sets(options)
        for values, scheme in [(v, "auto") for v in sets] + [(sets[0], "light"), (sets[0], "dark")]:
            for lang in ("en", "vi"):
                form = {"lang": lang, "branding": "on", "scheme": scheme}
                form |= {f"opt.{k}": str(v).lower() if isinstance(v, bool) else v for k, v in values.items()}
                status, _ = get("/_kit/set?" + urlencode(form))
                if status != 303:
                    return [f"themes/{name}: the preview refused the options {values} ({status})"], count
                for path in PAGES:
                    status, html = get(path)
                    count += 1
                    if status != (404 if path == "/missing" else 200):
                        errors[f"themes/{name}: page {path}: status {status}"] = True
                    for p in page_problems(path, html):
                        errors[f"themes/{name}: page {path}: {p}"] = True
        return list(errors), count
    finally:
        server.kill()
        server.wait()


def main(names):
    root = Path(__file__).resolve().parent.parent
    failed = False
    for name in names or sys.exit("usage: check_rendered.py THEME [...]"):
        errors, count = check(root, os.environ.get("FPOST_THEME", "fpost-theme"), name)
        for e in errors:
            print(f"error: {e}")
        failed |= bool(errors)
        if not errors:
            print(f"OK: security of the rendered pages ({name}, {count} pages)")
    sys.exit(failed)


if __name__ == "__main__":
    main(sys.argv[1:])
