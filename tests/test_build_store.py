"""Tests of the store builder, without network."""

import hashlib
import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import build_store as store  # noqa: E402

PNG = b"\x89PNG\r\n\x1a\nxx"


def theme_zip(name="demo", version="1.0.0", screenshot=PNG):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        z.writestr("theme.toml", f'name = "{name}"\nversion = "{version}"\nfeatherpost = "1"\nlicense = "MIT"\n')
        if screenshot:
            z.writestr("assets/screenshot.png", screenshot)
    return data.getvalue()


class Store(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.zips = self.root / "zips"
        for d in ("catalog", "themes/demo", "zips"):
            (self.root / d).mkdir(parents=True)
        (self.root / "themes/demo/theme.toml").write_text("")

    def catalog(self, *versions, head='title = { en = "Demo", vi = "Demo" }\nmade_for = { en = "All", vi = "All" }\ndescription = { en = "A", vi = "B" }\n'):
        text = head
        for version, sha, yanked in versions:
            text += f'[[versions]]\nversion = "{version}"\nsha256 = "{sha}"\nyanked = {str(yanked).lower()}\n'
        (self.root / "catalog/demo.toml").write_text(text, encoding="utf-8")

    def release(self, data, version="1.0.0"):
        (self.zips / f"demo-{version}.zip").write_bytes(data)
        return hashlib.sha256(data).hexdigest()

    def build(self, out="out"):
        return store.build(self.root, self.root / out, self.zips, 7, check=False)

    def assertRefused(self, text, call=None):
        with self.assertRaises(store.StoreError) as e:
            (call or self.build)()
        self.assertIn(text, str(e.exception))

    def test_index(self):
        data = theme_zip()
        self.catalog(("1.1.0", "0" * 64, True), ("1.0.0", self.release(data), False))
        self.build()
        out = self.root / "out"
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["demo-1.0.0.png", "demo-1.0.0.zip", "index.json"])
        self.assertEqual((out / "demo-1.0.0.zip").read_bytes(), data)
        self.assertEqual(json.loads((out / "index.json").read_text(encoding="utf-8")), {
            "format": 1, "sequence": 7, "themes": [{
                "name": "demo", "title": {"en": "Demo", "vi": "Demo"}, "description": {"en": "A", "vi": "B"},
                "versions": [{
                    "version": "1.0.0", "contract": "1", "license": "MIT", "size": len(data),
                    "sha256": hashlib.sha256(data).hexdigest(), "screenshot_size": len(PNG),
                    "screenshot_sha256": hashlib.sha256(PNG).hexdigest()}],
                "yanked": ["1.1.0"]}]})
        self.build("again")
        self.assertEqual((out / "index.json").read_bytes(), (self.root / "again/index.json").read_bytes())

    def test_a_replaced_release_is_refused(self):
        self.catalog(("1.0.0", self.release(theme_zip()), False))
        self.release(theme_zip(screenshot=PNG + b"changed"))
        self.assertRefused("SHA-256")

    def test_the_zip_must_hold_the_listed_theme(self):
        self.catalog(("1.0.0", self.release(theme_zip(version="1.0.1")), False))
        self.assertRefused("holds demo 1.0.1")

    def test_screenshot_is_needed(self):
        self.catalog(("1.0.0", self.release(theme_zip(screenshot=None)), False))
        self.assertRefused("no assets/screenshot.png")

    def test_catalog_rules(self):
        def read():
            return store.read_catalog(self.root)

        sha = "a" * 64
        self.catalog(("1.10.0", sha, False), ("1.9.0", sha, False))
        read()
        self.catalog(("1.9.0", sha, False), ("1.10.0", sha, False))
        self.assertRefused("newest first", read)
        self.catalog(("1.0", sha, False))
        self.assertRefused("bad version", read)
        self.catalog(("1.0.0", "A" * 64, False))
        self.assertRefused("bad sha256", read)
        self.catalog(("1.0.0", sha, False), head='title = { en = "Demo" }\nmade_for = { en = "All", vi = "All" }\ndescription = { en = "A", vi = "B" }\n')
        self.assertRefused("en and vi", read)
        self.catalog(("1.0.0", sha, False), head='title = { en = "D", vi = "D" }\nmade_for = { en = "All", vi = "All" }\ndescription = { en = "a\\nb", vi = "B" }\n')
        self.assertRefused("one line", read)
        (self.root / "catalog/demo.toml").rename(self.root / "catalog/other.toml")
        self.catalog(("1.0.0", sha, False))
        (self.root / "catalog/other.toml").write_text((self.root / "catalog/demo.toml").read_text())
        self.assertRefused("no themes/other/", read)


if __name__ == "__main__":
    unittest.main()
