#!/usr/bin/env python3
"""Builds the website of the themes from the built store, catalog/ and website/.

Usage: scripts/build_store.py --out site/store/v1
       scripts/build_site.py --store site/store/v1 --out site

Each theme is shown as in the newest zip the store offers: version, size, colour
sets. Its pictures are in website/img/<theme>/ (scripts/shoot_site.py); a missing
one stops the build. Vietnamese is at the root, English in en/. Links are relative,
so the files work on any host. Python 3.11 or later, no packages.
"""

import argparse
import json
import re
import shutil
import sys
import tomllib
import zipfile
from html import escape
from pathlib import Path

import build_store

URL = "https://featherpost.github.io/themes/"
GITHUB = "https://github.com/featherpost"
# Folders of the site, which no theme may be named after.
TAKEN = {"en", "fonts", "img", "store"}
COLOURS = re.compile(r"'([a-z0-9-]+)': \['(#[0-9a-fA-F]{6})', '(#[0-9a-fA-F]{6})'\]")
SCREENS = {"desktop": ("", 1280, 800), "phone": ("-phone", 585, 1170)}

TEXT = {
    "vi": {
        "site": "Theme Featherpost", "heading": "Theme cho blog Featherpost",
        "intro": "Các theme miễn phí cho blog Featherpost: xem thử từng bộ màu, nền sáng và tối, rồi cài vào blog.",
        "how": "Cách cài", "other": "English", "other_short": "EN", "as_list": "Xem dạng danh sách",
        "switch": "Đổi lưới / danh sách", "name": "Tên", "for": "Hợp với blog", "sets": "Bộ màu", "n_sets": "{n} bộ màu",
        "version": "Phiên bản", "size": "Dung lượng", "licence": "Giấy phép", "back": "Tất cả theme",
        "background": "Nền", "light": "Sáng", "dark": "Tối", "screen": "Màn hình", "desktop": "Máy tính", "phone": "Điện thoại",
        "download": "Tải {theme} {version}", "from_admin": "Cài từ trang quản trị", "facts": "Thông tin bản này", "photos": "Ảnh demo",
        "picture": "Trang chủ của một blog dùng theme {theme}", "in_set": ", bộ màu {set}", "in_dark": ", nền tối", "on_phone": ", trên điện thoại",
        "install": "Cài vào blog", "install_note": "Trong trang quản trị, không cần tải file. Cần Featherpost 0.4.0-rc.9 trở lên.",
        "steps": [("Mở Blog › Theme › Kho theme", "Danh sách ở đó giống trang này."),
                  ("Bấm Cài", "Blog vẫn giữ theme cũ, người đọc chưa thấy gì."),
                  ("Bấm Xem trước", "Theme hiện trên bài viết của bạn, chỉ mình bạn thấy."),
                  ("Bấm Kích hoạt", "Muốn đổi lại thì kích hoạt theme cũ.")],
        "older": "Bản Featherpost cũ hơn: tải file zip ở trang của theme rồi tải lên trong Blog › Theme.",
        "open_source": "Mã nguồn mở, giấy phép AGPL-3.0", "about": "Featherpost là gì?", "make": "Tự làm theme",
        "lost": "Không có trang này", "lost_link": "Xem tất cả theme",
    },
    "en": {
        "site": "Featherpost themes", "heading": "Themes for your Featherpost blog",
        "intro": "Free themes for Featherpost blogs: try every colour set in light and dark, then install one.",
        "how": "How to install", "other": "Tiếng Việt", "other_short": "VI", "as_list": "Show as a list",
        "switch": "Grid or list", "name": "Name", "for": "Made for", "sets": "Colour set", "n_sets": "{n} colour sets",
        "version": "Version", "size": "Size", "licence": "Licence", "back": "All themes",
        "background": "Background", "light": "Light", "dark": "Dark", "screen": "Screen", "desktop": "Desktop", "phone": "Phone",
        "download": "Download {theme} {version}", "from_admin": "Install from the admin", "facts": "About this version", "photos": "Demo photos",
        "picture": "Front page of a blog with the theme {theme}", "in_set": ", colour set {set}", "in_dark": ", dark", "on_phone": ", on a phone",
        "install": "Install a theme", "install_note": "In the admin, without downloading a file. Needs Featherpost 0.4.0-rc.9 or later.",
        "steps": [("Open Blog › Theme › Theme store", "It lists the same themes as this page."),
                  ("Press Install", "Your blog keeps its theme; readers see no change."),
                  ("Press Preview", "The theme on your own posts, visible only to you."),
                  ("Press Activate", "To go back, activate the old theme.")],
        "older": "Older Featherpost: download the zip on the theme's page and upload it in Blog › Theme.",
        "open_source": "Open source, AGPL-3.0", "about": "What is Featherpost?", "make": "Make a theme",
        "lost": "This page does not exist", "lost_link": "See all themes",
    },
}

LOGO = ('<svg viewBox="0 0 64 64" aria-hidden="true"><path fill="currentColor" fill-rule="evenodd" d="M32 62 L44 37 C48 33 51 27 50.6 20.6 C50.2 12.6 45.4 6 40 2.8 C38.8 2 37.6 1.8 36.6 2.4 '
        'C29.5 6.4 22.6 10.2 18.4 14.6 C21.6 15.6 24.2 17.6 26 20.8 C22.8 19 19.6 18.4 16.2 18.6 C14.9 20.4 14.1 22.2 13.9 24.2 C17.4 24.8 20.4 26.6 22.6 29.6 C19.6 28.2 16.8 27.8 13.9 28.2 '
        'C14 30 14.6 31.6 15.8 32.8 C17 35 18.4 36.2 20 37 Z M30.3 56.5 L30.3 33.7 L25 33.7 A1.7 1.7 0 0 1 25 30.3 L30.3 30.3 C30.3 23.4 33.8 18.4 39.7 17.3 A1.7 1.7 0 0 1 40.3 20.7 '
        'C36 21.6 33.7 24.8 33.7 30.3 L39 30.3 A1.7 1.7 0 0 1 39 33.7 L33.7 33.7 L33.7 56.5 A1.7 1.7 0 0 1 30.3 56.5 Z"/></svg>')
GRID_ICON = ('<svg class="is-grid" viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="3.5" width="7" height="7" rx="1.5"/><rect x="13.5" y="3.5" width="7" height="7" rx="1.5"/>'
             '<rect x="3.5" y="13.5" width="7" height="7" rx="1.5"/><rect x="13.5" y="13.5" width="7" height="7" rx="1.5"/></svg>')
LIST_ICON = '<svg class="is-list" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6h12M9 12h12M9 18h12M4 6h.01M4 12h.01M4 18h.01"/></svg>'


class SiteError(Exception):
    pass


def read_sets(name, zip_file):
    """The colour sets of a theme: [{key, label, main, accent}], without `custom`."""
    with zipfile.ZipFile(zip_file) as z:
        manifest = tomllib.loads(z.read("theme.toml").decode("utf-8"))
        colours = {k: (m, a) for k, m, a in COLOURS.findall(z.read("templates/base.html").decode("utf-8"))}
    sets = []
    for option in manifest.get("options", []):
        if option["key"] == "palette":
            for choice in option["choices"]:
                key = choice["value"]
                if key == "custom":
                    continue
                if key not in colours:
                    raise SiteError(f"{name}: templates/base.html has no colours for the set {key!r}")
                sets.append({"key": key, "label": choice["label"], "main": colours[key][0], "accent": colours[key][1]})
    return sets


def read_photos(root, name):
    """Who took the photos of the demo blog: `A, B (Unsplash License)`, or nothing."""
    file = root / "website/demo" / f"{name}.toml"
    photos = tomllib.loads(file.read_text(encoding="utf-8")).get("photos", []) if file.is_file() else []
    by_licence = {}
    for photo in photos:
        by_licence.setdefault(photo["license"], []).append(photo["author"])
    return "; ".join(f"{', '.join(authors)} ({licence})" for licence, authors in by_licence.items())


def read_themes(root, store):
    entries = {e["name"]: e for e in build_store.read_catalog(root)}
    themes = []
    for item in json.loads((store / "index.json").read_text(encoding="utf-8"))["themes"]:
        name = item["name"]
        if not item["versions"]:
            continue  # every version is withdrawn
        if name in TAKEN:
            raise SiteError(f"{name}: the website needs this name for itself")
        newest = item["versions"][0]
        sets = read_sets(name, store / f"{name}-{newest['version']}.zip")
        looks = [s["key"] for s in sets] or ["default"]
        for look in looks:
            for dark in ("", "-dark"):
                for suffix, _, _ in SCREENS.values():
                    picture = f"website/img/{name}/{look}{dark}{suffix}.webp"
                    if not (root / picture).is_file():
                        raise SiteError(f"{picture} is missing: run scripts/shoot_site.py {name}")
        themes.append({**newest, "name": name, "title": item["title"], "description": item["description"],
                       "made_for": entries[name]["made_for"], "sets": sets, "looks": looks,
                       "photos": read_photos(root, name)})
    if not themes:
        raise SiteError("the store offers no theme")
    return themes


def size(bytes_, lang):
    text = f"{bytes_ / 1e6:.1f} MB"
    return text.replace(".", ",") if lang == "vi" else text


def head(lang, path, up, title, description, image=None, style=""):
    """Everything up to <body>. `path` is the page's address below its language."""
    urls = {"vi": URL + path, "en": f"{URL}en/{path}"}
    alternates = "\n".join(f'<link rel="alternate" hreflang="{k}" href="{u}">' for k, u in urls.items())
    picture = f'\n<meta property="og:image" content="{URL}{image}">' if image else ""
    return f'''<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self'; font-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{escape(title)}</title>
<meta name="description" content="{escape(description)}">
<link rel="canonical" href="{urls[lang]}">
{alternates}
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(description)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{urls[lang]}">{picture}
<link rel="icon" type="image/svg+xml" href="{up}icon.svg">
<link rel="stylesheet" href="{up}site.css">{f"{chr(10)}<style>{chr(10)}{style}{chr(10)}</style>" if style else ""}
</head>
'''


def other_language(lang, href):
    t = TEXT[lang]
    other = "en" if lang == "vi" else "vi"
    return (f'<a href="{href}" hreflang="{other}" lang="{other}" aria-label="{t["other"]}">'
            f'<span class="long">{t["other"]}</span><span class="short">{t["other_short"]}</span></a>')


def dot_style(s):
    return f'--m:{s["main"]};--a:{s["accent"]}'


def index_page(themes, lang):
    t = TEXT[lang]
    up, other = ("", "en/") if lang == "vi" else ("../", "../")
    items = []
    for theme in themes:
        name = theme["name"]
        dots = ""
        if theme["sets"]:
            inner = "".join(f'<i style="{dot_style(s)}"></i>' for s in theme["sets"])
            dots = f'<span class="dots" role="img" aria-label="{t["n_sets"].format(n=len(theme["sets"]))}">{inner}</span>'
        items.append(f'''<li><a class="file" href="{name}/">
<img src="{up}img/{name}/{theme["looks"][0]}.webp" width="1280" height="800" alt="">
<span class="name name-{name}">{escape(theme["title"][lang])}</span>
<span class="for">{escape(theme["made_for"][lang])}</span>
{dots or '<span class="dots"></span>'}
<span class="num">{theme["version"]}</span>
<span class="num">{size(theme["size"], lang)}</span></a></li>''')
    steps = "\n".join(f"<li>{a}<span>{b}</span></li>" for a, b in t["steps"])
    columns = "".join(f"<span>{x}</span>" for x in ("", t["name"], t["for"], t["sets"], t["version"], t["size"]))
    return head(lang, "", up, t["heading"], t["intro"], f'img/{themes[0]["name"]}/{themes[0]["looks"][0]}.webp') + f'''<body>
<header class="top"><a class="home" href="./">{LOGO}{t["site"]}</a>
<label class="switch" title="{t["switch"]}"><input type="checkbox" id="list" aria-label="{t["as_list"]}">{GRID_ICON}{LIST_ICON}</label>
<a href="#install">{t["how"]}</a>
{other_language(lang, other)}</header>
<script src="{up}site.js"></script>
<main>
<section class="files"><h1>{t["heading"]}</h1>
<div class="cols" aria-hidden="true">{columns}</div>
<ul>
{chr(10).join(items)}
</ul></section>
<section class="install" id="install"><div><h2>{t["install"]}</h2><p>{t["install_note"]}</p></div>
<div><ol>
{steps}
</ol><p>{t["older"]}</p></div></section>
</main>
<footer class="foot"><span>{t["open_source"]}</span><a href="{GITHUB}/featherpost">{t["about"]}</a><a href="{GITHUB}/themes/blob/main/THEME-GUIDE.md">{t["make"]}</a><a href="{GITHUB}/themes">GitHub</a></footer>
</body>
</html>
'''


def choices(group, items):
    """Radio buttons: (id, label, extra html, style)."""
    return '<div class="sets">' + "".join(
        f'<label{f" style={chr(34)}{style}{chr(34)}" if style else ""}><input type="radio" name="{group}" id="{id_}"{" checked" if n == 0 else ""}>{extra}{escape(label)}</label>'
        for n, (id_, label, extra, style) in enumerate(items)) + "</div>"


def theme_page(theme, lang):
    """One theme. CSS alone shows the picture of the chosen set, light or dark and screen."""
    t, name = TEXT[lang], theme["name"]
    title, version = theme["title"][lang], theme["version"]
    up, other = ("../", f"../en/{name}/") if lang == "vi" else ("../../", f"../../{name}/")
    rules, pictures = [], []
    for n, look in enumerate(theme["looks"]):
        chosen = f":has(#set-{look}:checked)" if theme["sets"] else ""
        label = ""
        if theme["sets"]:
            rules.append(f'.room{chosen}{{--main:{theme["sets"][n]["main"]}}}')
            label = t["in_set"].format(set=theme["sets"][n]["label"][lang])
        for tone in ("light", "dark"):
            for screen, (suffix, width, height) in SCREENS.items():
                file = f'{look}{"-dark" if tone == "dark" else ""}{suffix}'
                rules.append(f".room{chosen}:has(#{tone}:checked):has(#{screen}:checked) .p-{file}{{display:block}}")
                alt = t["picture"].format(theme=title) + label + (t["in_dark"] if tone == "dark" else "") + (t["on_phone"] if screen == "phone" else "")
                pictures.append(f'<img class="{screen} p-{file}" src="{up}img/{name}/{file}.webp" width="{width}" height="{height}" loading="lazy" alt="{escape(alt)}">')
    sets = ""
    if theme["sets"]:
        sets = f'<fieldset><legend>{t["sets"]}</legend>' + choices("set", [
            (f'set-{s["key"]}', s["label"][lang], '<span class="dot"></span>', dot_style(s)) for s in theme["sets"]]) + "</fieldset>\n"
    tone = choices("tone", [("light", t["light"], "", ""), ("dark", t["dark"], "", "")])
    screen = choices("screen", [("desktop", t["desktop"], "", ""), ("phone", t["phone"], "", "")])
    steps = "".join(f"<li>{a}</li>" for a, _ in t["steps"])
    facts = "".join(f"<div><dt>{k}</dt><dd>{escape(v)}</dd></div>" for k, v in (
        (t["version"], version), (t["size"], size(theme["size"], lang)), (t["licence"], theme["license"]), ("SHA-256", theme["sha256"]),
        (t["photos"], theme["photos"])) if v)
    zip_url = f"{build_store.RELEASES}/{name}-v{version}/{name}-{version}.zip"
    return head(lang, f"{name}/", up, f'{title}: {t["site"]}', theme["description"][lang], f'img/{name}/{theme["looks"][0]}.webp', "\n".join(rules)) + f'''<body>
<main class="room">
<div class="panel">
<div class="back"><a href="../">‹ {t["back"]}</a>{other_language(lang, other)}</div>
<h1 class="name name-{name}">{escape(title)}</h1>
<p>{escape(theme["description"][lang])}</p>
{sets}<a class="btn" href="{zip_url}">{escape(t["download"].format(theme=title, version=version))}</a>
<details><summary>{t["from_admin"]}</summary><ol>{steps}</ol></details>
<details><summary>{t["facts"]}</summary><dl>{facts}</dl></details>
</div>
<div class="stage">
<div class="tools"><fieldset><legend class="vh">{t["background"]}</legend>{tone}</fieldset><fieldset><legend class="vh">{t["screen"]}</legend>{screen}</fieldset></div>
{chr(10).join(pictures)}
</div>
</main>
</body>
</html>
'''


def lost_page():
    """GitHub Pages shows it at any address, so its links are absolute."""
    t = TEXT["vi"]
    base = "/" + URL.split("/", 3)[3]
    return head("vi", "404.html", base, t["lost"], t["intro"]).replace("</title>", '</title>\n<meta name="robots" content="noindex">', 1) + f'''<body>
<main class="files"><h1>{t["lost"]}</h1><p><a href="{base}">{t["lost_link"]}</a></p>
<p lang="en">{TEXT["en"]["lost"]}. <a href="{base}en/">{TEXT["en"]["lost_link"]}</a></p></main>
</body>
</html>
'''


def build(root, store, out):
    themes = read_themes(root, store)

    def write(path, text):
        file = out / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")

    for lang, folder in (("vi", ""), ("en", "en/")):
        write(f"{folder}index.html", index_page(themes, lang))
        for theme in themes:
            write(f"{folder}{theme['name']}/index.html", theme_page(theme, lang))
    write("404.html", lost_page())
    write("icon.svg", LOGO.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ').replace(' aria-hidden="true"', "")
          .replace("currentColor", "#20242c").replace("<path", "<style>@media (prefers-color-scheme:dark){path{fill:#fff}}</style><path"))
    for file in ("site.css", "site.js"):
        shutil.copy(root / "website" / file, out / file)
    shutil.copytree(root / "website/fonts", out / "fonts", dirs_exist_ok=True)
    for theme in themes:
        shutil.copytree(root / "website/img" / theme["name"], out / "img" / theme["name"], dirs_exist_ok=True)
    return themes


def main():
    parser = argparse.ArgumentParser(description="Builds the website of the themes.")
    parser.add_argument("--store", type=Path, required=True, help="what build_store.py wrote")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        themes = build(Path(__file__).resolve().parent.parent, args.store, args.out)
    except (SiteError, build_store.StoreError, OSError, KeyError, ValueError, zipfile.BadZipFile) as e:
        sys.exit(f"error: {e}")
    print(f"OK: website of {len(themes)} themes in {args.out}")


if __name__ == "__main__":
    main()
