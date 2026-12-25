"""Tests of the theme conventions: python3 -m unittest discover -s tests"""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import check_conventions  # noqa: E402

OPTION = '[[options]]\nkey = "{}"\ntype = "{}"\n'
PALETTE = OPTION.format("palette", "select") + 'choices = [{{ value = "{}" }}, {{ value = "{}" }}]\n'
CSS = """/* transition: 1s; outline: none */
:root{color-scheme:light dark}:focus-visible{outline:3px solid red}
h2{font-family:var(--font-heading,serif)}
.prose{font:calc(19px*var(--font-scale,1))/1.7 var(--font-body,serif)}
@media (prefers-reduced-motion: no-preference){a{transition:color .1s}}
"""


class Conventions(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.theme = self.root / "themes" / "demo"
        self.write("theme.toml", PALETTE.format("a", "custom") + OPTION.format("main", "color")
                   + OPTION.format("accent", "color") + OPTION.format("show_toc", "boolean"))
        for lang in ("en", "vi"):
            self.write(f"locales/{lang}.toml", '"nav.posts" = "x"\n"tag.posts_one" = "x"\n')
        self.write("templates/base.html", '<html lang="{{ site.language }}"><a href="#main">x</a>'
                   '<main id="main"></main><a href="{{ nav.feed }}">x</a>{% if nav.about %}{% endif %}')
        self.write("templates/about.html", "")
        self.write("templates/_nav_links.html", "")
        self.write("assets/style.css", CSS)
        self.write("assets/icon.svg", "<svg/>")
        self.write("assets/fonts/OFL-some-font.txt", "")
        self.write("README.md", "# Demo\n\n## Tuỳ chọn\n\n## Giấy phép\n")

    def write(self, path, content):
        file = self.theme / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content, encoding="utf-8")

    def assertRefused(self, text):
        errors = check_conventions.check_theme(self.root, "demo")
        self.assertTrue(any(text in e for e in errors), errors)

    def test_good_theme_passes(self):
        self.assertEqual(check_conventions.check_theme(self.root, "demo"), [])

    def test_options(self):
        for options, message in (
            (OPTION.format("main", "text"), "option main must be a color"),
            (OPTION.format("hide_toc", "boolean"), "what \"on\" does"),
            (PALETTE.format("custom", "a"), "last choice"),
            (PALETTE.format("a", "custom"), "main and accent are needed"),
            ("".join(OPTION.format(f"o{i}", "text") for i in range(11)), "11 options"),
        ):
            with self.subTest(message):
                self.write("theme.toml", options)
                self.assertRefused(message)

    def test_string_keys(self):
        for key in ("posts", "kitchen.title", "nav.Posts", "nav.all-posts"):
            with self.subTest(key):
                self.write("locales/vi.toml", f'"{key}" = "x"\n')
                self.assertRefused(key)

    def test_style(self):
        for old, new, message in (
            ("var(--font-heading,serif)", "serif", "--font-heading"),
            ("var(--font-scale,1)", "1", "--font-scale"),
            ("color-scheme:light dark", "color-scheme:light", "dark mode"),
            (":focus-visible{", "a{", "no :focus-visible"),
            ("outline:3px solid red", "outline:0", "removes the focus outline"),
            ("@media (prefers-reduced-motion: no-preference)", "@media print", "motion"),
            ("h2{", "h2{animation-name:x;", "motion"),
        ):
            with self.subTest(message):
                self.write("assets/style.css", CSS.replace(old, new))
                self.assertRefused(message)

    def test_files(self):
        for path, message in (
            ("templates/_NavLinks.html", "_lowercase_words"),
            ("assets/My Photo.png", "lowercase ASCII"),
            ("assets/ảnh.png", "lowercase ASCII"),
        ):
            with self.subTest(path):
                self.write(path, "")
                self.assertRefused(message)
        for path in ("templates/about.html", "assets/icon.svg", "README.md"):
            with self.subTest(path):
                (self.theme / path).unlink()
                self.assertRefused(path)

    def test_the_readers_choice_may_be_a_class_of_the_page(self):
        base = (self.theme / "templates/base.html").read_text()
        plain, choice = '<html lang="{{ site.language }}">', ' class="{{ color_scheme.current }}">'
        self.write("templates/base.html", base.replace(plain, plain[:-1] + choice))
        self.assertEqual(check_conventions.check_theme(self.root, "demo"), [])
        self.write("templates/base.html", base.replace(plain, "<html" + choice))
        self.assertRefused("the page's language")

    def test_base_and_readme(self):
        self.write("templates/base.html", "<html>")
        for message in ("language", "skips to the content", "feed", "nav.about"):
            self.assertRefused(message)
        self.write("README.md", "# Demo\n\n## Options\n")
        self.assertRefused("## Tuỳ chọn")

    def test_weight(self):
        for path, kib, message in (
            ("assets/more.css", 40, "style sheets"),
            ("assets/fonts/some-font.woff2", 301, "fonts"),
            ("assets/photo.jpg", 201, "pictures"),
            ("assets/screenshot.png", 1537, "screenshot"),
        ):
            with self.subTest(path):
                self.write(path, "x" * kib * 1024)
                self.assertRefused(message)


if __name__ == "__main__":
    unittest.main()
