#!/usr/bin/env python3
"""Checks the rules of this repository that `fpost-theme check` does not know.

Usage: scripts/check_repo.py [THEME ...]     (default: every theme)

Finding external addresses is a source check for honest mistakes; it does not
replace reading the change. Needs Python 3.11 or later, nothing else.
"""

import re
import struct
import subprocess
import sys
import tomllib
from pathlib import Path

SCREENSHOT = (1280, 800)
# An address on another site: http(s)://… anywhere, or //… where a value starts.
EXTERNAL = re.compile(r"""https?://(?!www\.w3\.org/)[^\s"'()<>]+|(?<=["'(=\s,])//[^\s"'()<>/]+""", re.I)
TAG = re.compile(r"""<([a-z][\w:-]*)((?:"[^"]*"|'[^']*'|[^"'>])*)>""", re.I)
STYLE = re.compile(r"<style\b[^>]*>(.*?)</style\s*>", re.I | re.S)


def external_in_css(text):
    return EXTERNAL.findall(re.sub(r"/\*.*?\*/", " ", text, flags=re.S))


def external_in_markup(text):
    """Addresses in <style> and in any tag but <a>, whose links load nothing."""
    text = re.sub(r"\{#.*?#\}|<!--.*?-->", " ", text, flags=re.S)
    found = [url for css in STYLE.findall(text) for url in external_in_css(css)]
    for tag, attributes in TAG.findall(text):
        if tag.lower() != "a":
            found += EXTERNAL.findall(attributes)
    return found


def png_size(data):
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        return None
    return struct.unpack(">II", data[16:24])


def git(root, *args):
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()


def changed_since_release(root, name, version):
    tag = f"{name}-v{version}"
    if not git(root, "tag", "--list", tag):
        return False
    path = f"themes/{name}"
    return bool(
        git(root, "diff", "--name-only", f"refs/tags/{tag}", "--", path)
        or git(root, "ls-files", "--others", "--exclude-standard", "--", path)
    )


def check_theme(root, folder):
    theme = root / "themes" / folder
    errors = []

    def error(path, message):
        errors.append(f"themes/{folder}/{path}: {message}")

    try:
        manifest = tomllib.loads((theme / "theme.toml").read_text(encoding="utf-8"))
        name, version = manifest["name"], manifest["version"]
    except (OSError, ValueError, KeyError) as e:
        error("theme.toml", f"cannot read name and version: {e!r}")
        return errors

    if name != folder:
        error("theme.toml", f"name is {name!r}, but the folder is {folder!r}")
    elif changed_since_release(root, name, version):
        error("theme.toml", f"{name} {version} is already released and the theme changed: raise version")

    screenshot = theme / "assets" / "screenshot.png"
    if not screenshot.is_file():
        error("assets/screenshot.png", "missing")
    else:
        size = png_size(screenshot.read_bytes())
        if size is None:
            error("assets/screenshot.png", "not a PNG file")
        elif size != SCREENSHOT:
            error("assets/screenshot.png", f"is {size[0]} x {size[1]}, must be 1280 x 800")

    for font in sorted(theme.rglob("*.woff2")):
        families = [
            f.stem.split("-", 1)[1]
            for f in font.parent.glob("*.txt")
            if f.stem.startswith(("OFL-", "LICENSE-"))
        ]
        if not any(font.stem == f or font.stem.startswith(f + "-") for f in families if f):
            error(font.relative_to(theme), "no licence beside it: add OFL-<family>.txt or LICENSE-<family>.txt")

    for pattern, find in (("*.css", external_in_css), ("*.html", external_in_markup), ("*.svg", external_in_markup)):
        for file in sorted(theme.rglob(pattern)):
            for url in find(file.read_text(encoding="utf-8", errors="replace")):
                error(file.relative_to(theme), f"loads from another site: {url}")
    return errors


def main(names):
    root = Path(__file__).resolve().parent.parent
    names = names or sorted(p.name for p in (root / "themes").iterdir() if p.is_dir())
    if not names:
        sys.exit("error: no themes found")
    errors = [e for name in names for e in check_theme(root, name)]
    for e in errors:
        print(f"error: {e}")
    if errors:
        sys.exit(1)
    print(f"OK: repository rules ({', '.join(names)})")


if __name__ == "__main__":
    main(sys.argv[1:])
