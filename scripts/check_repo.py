#!/usr/bin/env python3
"""Checks the rules of this repository that `fpost-theme check` does not know.

Usage: scripts/check_repo.py [THEME ...]     (default: every theme)

The security rules are in check_security.py. Python 3.11 or later, no packages.
"""

import struct
import subprocess
import sys
import tomllib
from pathlib import Path

SCREENSHOT = (1280, 800)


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
