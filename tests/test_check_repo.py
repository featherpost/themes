"""Tests of the repository rules: python3 -m unittest discover -s tests"""

import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import check_repo  # noqa: E402


def png(width, height):
    return b"\x89PNG\r\n\x1a\n" + struct.pack(">I4sII", 13, b"IHDR", width, height)


class RepoRules(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.theme = self.root / "themes" / "demo"
        self.write("theme.toml", 'name = "demo"\nversion = "1.0.0"\n')
        self.write("templates/base.html", "<p>hello</p>")
        self.write("assets/style.css", "body{color:red}")
        self.write("assets/screenshot.png", png(1280, 800))
        self.git("init", "-q")
        self.commit()

    def write(self, path, content):
        file = self.theme / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(content if isinstance(content, bytes) else content.encode())

    def git(self, *args):
        subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.com",
             "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *args],
            cwd=self.root, check=True, capture_output=True,
        )

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "x")

    def errors(self):
        return check_repo.check_theme(self.root, "demo")

    def assertRefused(self, text):
        self.assertTrue(any(text in e for e in self.errors()), self.errors())

    def test_good_theme_passes(self):
        self.assertEqual(self.errors(), [])

    def test_folder_name_must_match(self):
        self.write("theme.toml", 'name = "other"\nversion = "1.0.0"\n')
        self.assertRefused("folder")

    def test_screenshot_size(self):
        self.write("assets/screenshot.png", png(1280, 720))
        self.assertRefused("1280 x 720")

    def test_screenshot_must_be_a_png(self):
        self.write("assets/screenshot.png", b"GIF89a")
        self.assertRefused("not a PNG")

    def test_screenshot_missing(self):
        (self.theme / "assets/screenshot.png").unlink()
        self.assertRefused("missing")

    def test_font_needs_its_own_licence(self):
        self.write("assets/fonts/nice-font-latin.woff2", b"x")
        self.write("assets/fonts/OFL-other.txt", "licence")
        self.assertRefused("licence")
        self.write("assets/fonts/OFL-nice-font.txt", "licence")
        self.assertEqual(self.errors(), [])

    def test_released_version_cannot_change(self):
        self.git("tag", "demo-v1.0.0")
        self.assertEqual(self.errors(), [])
        self.write("assets/style.css", "body{color:blue}")
        self.assertRefused("already released")  # uncommitted
        self.commit()
        self.assertRefused("already released")
        self.write("theme.toml", 'name = "demo"\nversion = "1.0.1"\n')
        self.assertEqual(self.errors(), [])

    def test_new_file_counts_as_a_change(self):
        self.git("tag", "demo-v1.0.0")
        self.write("assets/new.css", "a{}")
        self.assertRefused("already released")

    def test_external_resources_in_css(self):
        for css in (
            "a{background:url(https://x.example/a.png)}",
            "a{background:url( '//x.example/a.png')}",
            '@import "HTTPS://x.example/a.css";',
            'a{background:image-set("//x.example/a.png" 1x)}',
        ):
            with self.subTest(css):
                self.write("assets/style.css", css)
                self.assertRefused("another site")

    def test_css_that_loads_nothing_external(self):
        self.write("assets/style.css", """/* https://x.example */
            a{background:url("fonts/a.woff2");mask:url("data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22/%3E")}
            b{background:url(data:image/png;base64,ab//cd==)}""")
        self.assertEqual(self.errors(), [])

    def test_external_resources_in_templates(self):
        for html in (
            '<img src="https://x.example/a.png">',
            "<img alt='a > b'\n src='//x.example/a.png'>",
            "<img src=https://x.example/a.png>",
            '<img srcset="/a.png 1x, https://x.example/b.png 2x">',
            '<link rel="stylesheet" href="https://x.example/a.css">',
            '<iframe src="https://x.example/"></iframe>',
            '<p style="background:url(https://x.example/a.png)">',
            "<style>a{background:url(//x.example/a.png)}</style>",
            '<form action="https://x.example/"></form>',
        ):
            with self.subTest(html):
                self.write("templates/base.html", html)
                self.assertRefused("another site")

    def test_ordinary_links_are_allowed(self):
        self.write("templates/base.html", """{# https://x.example #}
            <a href="https://github.com/featherpost/featherpost">Featherpost</a>
            <link rel="canonical" href="{{ canonical }}"><img src="{{ asset_url('a.png') }}">
            <svg xmlns="http://www.w3.org/2000/svg"></svg> text https://x.example""")
        self.assertEqual(self.errors(), [])

    def test_external_image_in_svg(self):
        self.write("assets/icon.svg", '<svg xmlns="http://www.w3.org/2000/svg"><image href="https://x.example/a.png"/></svg>')
        self.assertRefused("another site")


if __name__ == "__main__":
    unittest.main()
