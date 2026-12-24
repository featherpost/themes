"""Tests of the website builder, without network or browser."""

import json
import re
import sys
import tempfile
import tomllib
import unittest
import zipfile
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import build_site as site  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PALETTE = """
[[options]]
key = "palette"
type = "select"
choices = [
  { value = "red", label = { en = "Red", vi = "Đỏ" } },
  { value = "sea", label = { en = "Sea", vi = "Biển" } },
  { value = "custom", label = { en = "Own", vi = "Tự chọn" } },
]
"""
SETS = "{% set sets = {'red': ['#aa0000', '#ffcccc'], 'sea': ['#0000aa', '#ccccff']} %}"


class Links(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.links, self.ids = [], []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key == "id":
                self.ids.append(value)
            elif key in ("src", "href") and not (tag == "link" and "://" in value):
                self.links.append((tag, value))


class Site(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.store, self.out = self.root / "store", self.root / "out"
        for d in ("catalog", "store", "website/fonts"):
            (self.root / d).mkdir(parents=True)
        for f in ("site.css", "site.js"):
            (self.root / "website" / f).write_text((ROOT / "website" / f).read_text(encoding="utf-8"), encoding="utf-8")
        for f in (ROOT / "website/fonts").glob("*.woff2"):
            (self.root / "website/fonts" / f.name).write_bytes(b"")
        self.themes = []

    def theme(self, name="demo", title="Demo", options=PALETTE, base=SETS, looks=("red", "sea"), versions=("1.2.0",)):
        (self.root / "themes" / name).mkdir(parents=True)
        (self.root / "themes" / name / "theme.toml").write_text("")
        text = json.dumps(title)
        (self.root / "catalog" / f"{name}.toml").write_text(
            f'title = {{ en = {text}, vi = {text} }}\nmade_for = {{ en = "All", vi = "Mọi blog" }}\n'
            f'description = {{ en = "A", vi = "B" }}\n[[versions]]\nversion = "1.2.0"\nsha256 = "{"a" * 64}"\n', encoding="utf-8")
        for v in versions:
            with zipfile.ZipFile(self.store / f"{name}-{v}.zip", "w") as z:
                z.writestr("theme.toml", f'name = "{name}"\n{options}')
                z.writestr("templates/base.html", base)
        pictures = self.root / "website/img" / name
        pictures.mkdir(parents=True)
        for look in looks:
            for end in ("", "-dark", "-phone", "-dark-phone"):
                (pictures / f"{look}{end}.webp").write_bytes(b"")
        self.themes.append({"name": name, "title": {"en": title, "vi": title}, "description": {"en": "A", "vi": "B"}, "yanked": [],
                            "versions": [{"version": v, "license": "MIT", "size": 1540000, "sha256": "a" * 64} for v in versions]})

    def build(self):
        (self.store / "index.json").write_text(json.dumps({"themes": self.themes}), encoding="utf-8")
        site.build(self.root, self.store, self.out)
        return {str(p.relative_to(self.out)): p.read_text(encoding="utf-8") for p in self.out.rglob("*.html")}

    def test_pages(self):
        self.theme()
        pages = self.build()
        self.assertEqual(set(pages), {"index.html", "demo/index.html", "en/index.html", "en/demo/index.html", "404.html"})
        self.assertIn('lang="vi"', pages["index.html"])
        self.assertIn('lang="en"', pages["en/index.html"])
        self.assertIn("1,5 MB", pages["demo/index.html"])
        self.assertIn("1.5 MB", pages["en/demo/index.html"])
        self.assertIn("releases/download/demo-v1.2.0/demo-1.2.0.zip", pages["demo/index.html"])
        self.assertIn(".room:has(#set-sea:checked){--main:#0000aa}", pages["demo/index.html"])
        self.assertNotIn("custom", pages["demo/index.html"])

    def test_links_stay_on_the_site_and_exist(self):
        self.theme()
        self.theme("plain", options="", base="", looks=("default",))
        for path, text in self.build().items():
            page = Links(text)
            self.assertEqual(len(page.ids), len(set(page.ids)), path)
            for tag, link in page.links:
                if link.startswith("https://"):
                    self.assertEqual(tag, "a", f"{path} loads {link}")
                    self.assertTrue(link.startswith(site.GITHUB + "/"), link)
                    continue
                if link.startswith("#"):
                    self.assertIn(link[1:], page.ids)
                    continue
                if link.startswith("/themes/"):
                    self.assertEqual(path, "404.html")
                    file = self.out / link.removeprefix("/themes/")
                else:
                    file = self.out / Path(path).parent / link
                self.assertTrue((file / "index.html" if link.endswith("/") or not link else file).is_file(), f"{path}: {link}")
        for font in re.findall(r"url\(([^)]+)\)", (self.out / "site.css").read_text(encoding="utf-8")):
            self.assertTrue((self.out / font).is_file(), font)

    def test_each_choice_shows_one_picture(self):
        self.theme()
        text = self.build()["demo/index.html"]
        self.assertEqual(text.count("{display:block}"), 8)
        for name in re.findall(r"\.p-([a-z-]+)\{display:block\}", text):
            self.assertEqual(text.count(f'p-{name}"'), 1)

    def test_catalog_text_is_escaped(self):
        self.theme(title='<b>"A" & B')
        for path, text in self.build().items():
            self.assertNotIn("<b>", text, path)
        self.assertIn("&lt;b&gt;&quot;A&quot; &amp; B", (self.out / "demo/index.html").read_text(encoding="utf-8"))

    def test_demo_photos_are_credited(self):
        self.theme()
        (self.root / "website/demo").mkdir()
        (self.root / "website/demo/demo.toml").write_text(
            '[[photos]]\nauthor = "Ann"\nlicense = "CC0"\n[[photos]]\nauthor = "Bo"\nlicense = "CC0"\n')
        self.assertIn("Ann, Bo (CC0)", self.build()["demo/index.html"])

    def test_every_demo_photo_has_its_source(self):
        folder = ROOT / "website/demo"
        listed = {}
        for file in folder.glob("*.toml"):
            for photo in tomllib.loads(file.read_text(encoding="utf-8")).get("photos", []):
                listed[photo["file"]] = photo
        self.assertEqual({p.name for p in folder.iterdir() if p.suffix not in (".toml", "") and p.name[0] != "."}, set(listed))
        for photo in listed.values():
            self.assertTrue(photo["author"] and photo["license"] and photo["source"].startswith("https://"), photo)

    def test_withdrawn_theme_is_left_out(self):
        self.theme()
        self.theme("old", versions=())
        self.assertNotIn("old/index.html", self.build())

    def assertRefused(self, text):
        with self.assertRaises(site.SiteError) as e:
            self.build()
        self.assertIn(text, str(e.exception))

    def test_missing_picture_is_refused(self):
        self.theme(looks=("red",))
        self.assertRefused("sea.webp is missing: run scripts/shoot_site.py demo")

    def test_set_without_colours_is_refused(self):
        self.theme(base="")
        self.assertRefused("no colours for the set 'red'")

    def test_reserved_name_is_refused(self):
        self.theme("store")
        self.assertRefused("needs this name")

    def test_both_languages_have_the_same_texts(self):
        self.assertEqual(set(site.TEXT["vi"]), set(site.TEXT["en"]))
        self.assertEqual(len(site.TEXT["vi"]["steps"]), len(site.TEXT["en"]["steps"]))


if __name__ == "__main__":
    unittest.main()
