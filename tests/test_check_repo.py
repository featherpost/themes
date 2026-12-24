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


if __name__ == "__main__":
    unittest.main()
