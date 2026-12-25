#!/usr/bin/env python3
"""Checks the conventions of THEME-GUIDE.md that a script can judge.

Usage: scripts/check_conventions.py [THEME ...]     (default: every theme)

Python 3.11 or later, no packages.
"""

import re
import sys
import tomllib
from pathlib import Path

KIB = 1024
MAX_OPTIONS = 10
SHARED_OPTIONS = {"palette": "select", "main": "color", "accent": "color", "show_toc": "boolean"}
AREAS = {"nav", "home", "post", "page", "tag", "tags", "search", "about", "error", "preview",
         "footer", "a11y"}
PICTURES = {".svg", ".png", ".jpg", ".webp"}
BASE = {
    '<html lang="{{ site.language }}"': "the page's language",  # a class may follow
    'href="#main"': "a link that skips to the content",
    'id="main"': "the target of the skip link",
    "nav.feed": "a link to the feed",
}
README_HEADINGS = ("## Tuỳ chọn", "## Giấy phép")


def without_comments(css):
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def without_media(css, condition):
    """`css` without the @media blocks whose condition contains `condition`."""
    out, at = [], 0
    for m in re.finditer(r"@media[^{]*\{", css):
        if m.start() < at or condition not in re.sub(r"\s", "", m.group()):
            continue
        out.append(css[at:m.start()])
        depth, at = 1, m.end()
        while depth and at < len(css):
            depth += {"{": 1, "}": -1}.get(css[at], 0)
            at += 1
    return "".join(out) + css[at:]


def check_options(options):
    if len(options) > MAX_OPTIONS:
        yield f"{len(options)} options, at most {MAX_OPTIONS}"
    types = {o.get("key"): o.get("type") for o in options}
    for option in options:
        key, kind = option.get("key", ""), option.get("type")
        if SHARED_OPTIONS.get(key, kind) != kind:
            yield f"option {key} must be a {SHARED_OPTIONS[key]}: its meaning is shared by all themes"
        if kind == "boolean" and re.match(r"(hide|no|disable|without)_", key):
            yield f"option {key}: name a boolean for what \"on\" does, such as show_…"
        if key == "palette" and kind == "select":
            values = [c.get("value") for c in option.get("choices", [])]
            if "custom" in values[:-1]:
                yield "option palette: custom must be the last choice"
            if "custom" in values and not {"main", "accent"} <= types.keys():
                yield "option palette has custom, so options main and accent are needed"


def check_css(css):
    for name in ("--font-heading", "--font-body", "--font-scale"):
        if not re.search(rf"var\(\s*{name}\s*,", css):
            yield f"never reads var({name}, fallback): the owner's font settings would do nothing"
    if not re.search(r"color-scheme\s*:[^;}]*dark", css):
        yield "no dark mode: set color-scheme: light dark"
    if ":focus-visible" not in css:
        yield "no :focus-visible style"
    if re.search(r"outline(-style|-width)?\s*:\s*(none|0)\b", css):
        yield "removes the focus outline"
    still = without_media(css, "prefers-reduced-motion:no-preference")
    if re.search(r"(?<![-\w])(transition|animation)(-[a-z]+)?\s*:(?!\s*none)", still):
        yield "motion must be inside @media (prefers-reduced-motion: no-preference)"


def check_theme(root, name):
    theme = root / "themes" / name
    errors = []

    def error(path, message):
        errors.append(f"themes/{name}/{path}: {message}")

    def read(path):
        try:
            return (theme / path).read_text(encoding="utf-8")
        except (OSError, ValueError):
            error(path, "missing or not UTF-8 text")
            return None

    def read_toml(path):
        text = read(path)
        try:
            return tomllib.loads(text or "")
        except ValueError as e:
            error(path, f"cannot be read: {e}")
            return {}

    for message in check_options(read_toml("theme.toml").get("options", [])):
        error("theme.toml", message)

    for lang in ("en", "vi"):
        for key in read_toml(f"locales/{lang}.toml"):
            area, dot, rest = key.partition(".")
            if not dot or area not in AREAS or not re.fullmatch(r"[a-z0-9_]+", rest):
                error(f"locales/{lang}.toml", f"key {key!r} must be <area>.<name>; areas: {', '.join(sorted(AREAS))}")

    base = read("templates/base.html")
    if base is not None:
        for text, what in BASE.items():
            if text not in base:
                error("templates/base.html", f"no {text}: {what}")
    templates = sorted((theme / "templates").rglob("*.html"))
    if not any("nav.about" in t.read_text(encoding="utf-8", errors="replace") for t in templates):
        error("templates", "nav.about is never used: the About page would have no menu item")
    if not (theme / "templates/about.html").is_file():
        error("templates/about.html", "missing")
    for template in templates:
        if template.name.startswith("_") and not re.fullmatch(r"_[a-z0-9]+(_[a-z0-9]+)*\.html", template.name):
            error(template.relative_to(theme), "name a partial _lowercase_words.html")

    assets = [f for f in sorted((theme / "assets").rglob("*")) if f.is_file() and not f.name.startswith(".")]
    sheets = [f for f in assets if f.suffix == ".css"]
    for message in check_css(without_comments("\n".join(f.read_text(encoding="utf-8", errors="replace") for f in sheets))):
        error("assets", message)
    if not (theme / "assets/icon.svg").is_file():
        error("assets/icon.svg", "missing")
    for file in assets:
        licence = file.suffix == ".txt" and file.name.startswith(("OFL-", "LICENSE-"))
        if not licence and not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*\.[a-z0-9]+", file.name):
            error(file.relative_to(theme), "name an asset in lowercase ASCII with -")

    screenshot = theme / "assets/screenshot.png"
    for what, files, limit in (
        ("style sheets", sheets, 40),
        ("fonts", [f for f in assets if f.suffix == ".woff2"], 300),
        ("pictures", [f for f in assets if f.suffix in PICTURES and f != screenshot], 200),
        ("screenshot", [f for f in assets if f == screenshot], 1536),
    ):
        size = sum(f.stat().st_size for f in files)
        if size > limit * KIB:
            error("assets", f"{what}: {size / KIB:.0f} KiB, at most {limit} KiB")

    readme = read("README.md")
    if readme is not None:
        for heading in README_HEADINGS:
            if heading not in readme.splitlines():
                error("README.md", f"no heading {heading!r}")
    return errors


def main(names):
    root = Path(__file__).resolve().parent.parent
    names = names or sorted(p.name for p in (root / "themes").iterdir() if p.is_dir())
    errors = [e for name in names for e in check_theme(root, name)]
    for e in errors:
        print(f"error: {e}")
    if errors:
        print("The conventions are explained in THEME-GUIDE.md")
        sys.exit(1)
    print(f"OK: conventions ({', '.join(names)})")


if __name__ == "__main__":
    main(sys.argv[1:])
