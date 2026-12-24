#!/usr/bin/env python3
"""Builds the files of the theme store from catalog/*.toml.

Usage: scripts/build_store.py --check            only check the catalog
       scripts/build_store.py --out DIR          build into DIR (new or empty)
           [--zips DIR]      take <name>-<version>.zip from DIR, not from Releases
           [--sequence N]    default: the time in seconds

Writes index.json and, for every version that is not yanked, the released zip
and its screenshot. Signing is a separate step (.github/workflows/store.yml).
Python 3.11 or later, no packages. FPOST_THEME names another fpost-theme binary.
"""

import argparse
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time
import tomllib
import urllib.request
import zipfile
from pathlib import Path

RELEASES = "https://github.com/featherpost/themes/releases/download"
ZIP_MAX = 20 * 1024 * 1024
SCREENSHOT_MAX = 3 * 1024 * 1024
NAME = re.compile(r"[a-z0-9-]{1,40}")
VERSION = re.compile(r"(0|[1-9]\d{0,5})\.(0|[1-9]\d{0,5})\.(0|[1-9]\d{0,5})")
SHA256 = re.compile(r"[0-9a-f]{64}")
TEXT_MAX = {"title": 60, "made_for": 40, "description": 200}


class StoreError(Exception):
    pass


def order(version):
    return tuple(int(n) for n in version.split("."))


def read_entry(file):
    """One catalog file, checked: {name, title, made_for, description, versions}."""

    def need(ok, message):
        if not ok:
            raise StoreError(f"catalog/{file.name}: {message}")

    try:
        entry = tomllib.loads(file.read_text(encoding="utf-8"))
    except ValueError as e:
        raise StoreError(f"catalog/{file.name}: {e}") from e
    need(NAME.fullmatch(file.stem), "the file name must be a theme name")
    need(set(entry) == {*TEXT_MAX, "versions"}, "needs exactly title, made_for, description and versions")
    for key, limit in TEXT_MAX.items():
        text = entry[key]
        need(isinstance(text, dict) and set(text) == {"en", "vi"}, f"{key} needs en and vi")
        for value in text.values():
            need(isinstance(value, str) and value.strip() == value and 0 < len(value) <= limit and value.isprintable(),
                 f"{key} must be one line of 1 to {limit} characters")
    versions = entry["versions"]
    need(isinstance(versions, list) and versions and all(isinstance(v, dict) for v in versions), "needs [[versions]]")
    for v in versions:
        need({"version", "sha256"} <= set(v) <= {"version", "sha256", "yanked"}, "a version has version, sha256 and yanked")
        need(isinstance(v["version"], str) and VERSION.fullmatch(v["version"]), f"bad version {v['version']!r}")
        need(isinstance(v["sha256"], str) and SHA256.fullmatch(v["sha256"]), f"bad sha256 of {v['version']}")
        need(isinstance(v.get("yanked", False), bool), "yanked is true or false")
    numbers = [order(v["version"]) for v in versions]
    need(numbers == sorted(set(numbers), reverse=True), "list each version once, newest first")
    return {"name": file.stem, **entry}


def read_catalog(root):
    entries = [read_entry(f) for f in sorted((root / "catalog").glob("*.toml"))]
    if not entries:
        raise StoreError("catalog/ is empty")
    for e in entries:
        if not (root / "themes" / e["name"] / "theme.toml").is_file():
            raise StoreError(f"catalog/{e['name']}.toml: there is no themes/{e['name']}/")
    return entries


def fetch(name, version, zips):
    if zips:
        return (zips / f"{name}-{version}.zip").read_bytes()
    url = f"{RELEASES}/{name}-v{version}/{name}-{version}.zip"
    with urllib.request.urlopen(url, timeout=60) as reply:
        return reply.read(ZIP_MAX + 1)


def read_zip(name, version, sha256, data):
    """(the version's index entry, its screenshot) of a released zip."""
    label = f"{name} {version}"
    if len(data) > ZIP_MAX:
        raise StoreError(f"{label}: the zip is over 20 MiB")
    found = hashlib.sha256(data).hexdigest()
    if found != sha256:
        raise StoreError(f"{label}: the released zip has SHA-256 {found}, the catalog says {sha256}")
    with zipfile.ZipFile(io.BytesIO(data)) as z:

        def member(path, limit):
            try:
                with z.open(path) as f:
                    content = f.read(limit + 1)
            except KeyError as e:
                raise StoreError(f"{label}: no {path}") from e
            if len(content) > limit:
                raise StoreError(f"{label}: {path} is too large")
            return content

        manifest = tomllib.loads(member("theme.toml", 256 * 1024).decode("utf-8"))
        screenshot = member("assets/screenshot.png", SCREENSHOT_MAX)
    if (manifest["name"], manifest["version"]) != (name, version):
        raise StoreError(f"{label}: the zip holds {manifest['name']} {manifest['version']}")
    if not screenshot.startswith(b"\x89PNG\r\n\x1a\n"):
        raise StoreError(f"{label}: the screenshot is not a PNG file")
    return {
        "version": version,
        "contract": manifest["featherpost"],
        "license": manifest["license"],
        "size": len(data),
        "sha256": sha256,
        "screenshot_size": len(screenshot),
        "screenshot_sha256": hashlib.sha256(screenshot).hexdigest(),
    }, screenshot


def build(root, out, zips=None, sequence=None, check=True):
    entries = read_catalog(root)
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise StoreError(f"{out} is not empty")
    themes = []
    for entry in entries:
        name, versions = entry["name"], []
        for v in entry["versions"]:
            if v.get("yanked"):
                continue
            version = v["version"]
            data = fetch(name, version, zips)
            item, screenshot = read_zip(name, version, v["sha256"], data)
            versions.append(item)
            file = out / f"{name}-{version}.zip"
            file.write_bytes(data)
            (out / f"{name}-{version}.png").write_bytes(screenshot)
            if check:
                kit = os.environ.get("FPOST_THEME", "fpost-theme")
                if subprocess.run([kit, "check", "--strict", file]).returncode:
                    raise StoreError(f"{name} {version}: refused by fpost-theme check")
        themes.append({
            "name": name,
            "title": entry["title"],
            "description": entry["description"],
            "versions": versions,
            "yanked": [v["version"] for v in entry["versions"] if v.get("yanked")],
        })
    index = {"format": 1, "sequence": int(time.time()) if sequence is None else sequence, "themes": themes}
    text = json.dumps(index, ensure_ascii=False, indent=1) + "\n"
    (out / "index.json").write_text(text, encoding="utf-8")
    return index


def main():
    parser = argparse.ArgumentParser(description="Builds the files of the theme store.")
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--check", action="store_true")
    what.add_argument("--out", type=Path)
    parser.add_argument("--zips", type=Path)
    parser.add_argument("--sequence", type=int)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    try:
        if args.check:
            print(f"OK: catalog ({', '.join(e['name'] for e in read_catalog(root))})")
        else:
            index = build(root, args.out, args.zips, args.sequence)
            print(f"OK: store of {len(index['themes'])} themes in {args.out}")
    except (StoreError, OSError, KeyError, ValueError, zipfile.BadZipFile) as e:
        sys.exit(f"error: {e}")


if __name__ == "__main__":
    main()
