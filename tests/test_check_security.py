"""Every rule of check_security.py, with the attack it must refuse."""

import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import check_rendered  # noqa: E402
import check_security as cs  # noqa: E402


def chunk(kind, data=b""):
    return struct.pack(">I4s", len(data), kind) + data + b"crc!"


PNG = b"\x89PNG\r\n\x1a\n"


class Templates(unittest.TestCase):
    def assertRefused(self, *sources):
        for html in sources:
            with self.subTest(html):
                self.assertTrue(cs.template_problems(html, ["note"])[0])

    def assertAllowed(self, *sources):
        for html in sources:
            with self.subTest(html):
                self.assertEqual(cs.template_problems(html, ["note"])[0], [])

    def test_loading_from_another_site(self):
        self.assertRefused(
            '<img src="https://x.example/a.png">',
            "<img alt='a > b'\n src='//x.example/a.png'>",
            "<img src=https://x.example/a.png>",
            '<img srcset="/a.png 1x, https://x.example/b.png 2x">',
            '<link rel="stylesheet" href="https://x.example/a.css">',
            '<p style="background:url(https://x.example/a.png)">',
            "<style>a{background:url(//x.example/a.png)}</style>",
            '<svg><image xlink:href="https://x.example/a"/></svg>',
            '<video poster="https://x.example/a"></video>',
        )

    def test_hidden_addresses(self):
        self.assertRefused(
            '<img src="&#104;ttps://x.example/a">',
            '<img src="ht\ntps://x.example/a">',
            r'<img src="https:\\x.example/a">',
            r'<img src="\\x.example/a">',
            """<img src="{{ 'https:' ~ '//x.example/a' }}">""",
            '<img src="http{% if true %}s:{% endif %}//x.example/a">',
            r'<p style="background:url(\68ttps://x.example/a)">',
        )

    def test_scripts_and_frames(self):
        self.assertRefused(
            "<ScRiPt>1</sCrIpT>", "<script src=/a.js></script>", '<img src="/a" onerror="x">', "<svg/onload=x>",
            '<a href="javascript:alert(1)">x</a>', '<a href="java&#10;script:alert(1)">x</a>',
            '<a href="data:text/html,x">x</a>', '<iframe src="/"></iframe>', '<iframe srcdoc="x"></iframe>',
            '<object data="/a"></object>', '<embed src="/a">',
        )

    def test_redirects_and_page_takeover(self):
        self.assertRefused(
            '<meta http-equiv="refresh" content="0;url=/x">', '<base href="/x/">',
            '<link rel="preconnect" href="/">', '<link rel="dns-prefetch" href="/">',
            '<a href="/" ping="/p">x</a>',
        )

    def test_forms_that_collect_data(self):
        self.assertRefused(
            '<form method="post" action="{{ nav.search }}"></form>',
            '<form action="https://x.example/"></form>', '<form action="/login"></form>',
            '<input type="password">', '<input type="EMAIL">', '<button formaction="/x">x</button>',
        )

    def test_the_light_dark_form_sends_only_the_choice(self):
        form = '<form action="{{ color_scheme.action }}" method="post">%s</form>'
        back = '<input type="hidden" name="back" value="{{ color_scheme.back }}">'
        self.assertAllowed(
            form % (back + '<button name="scheme" value="dark" aria-label="{{ t(\'scheme.dark\') }}"><svg></svg></button>'
                    '{% if x %}<button type="submit" name="scheme" value="light">x</button>{% endif %}'),
            '<form action="/color-scheme" method="post"><input type="hidden" name="back" value="/search?q=a"></form>',
        )
        self.assertRefused(
            # Another method or address.
            '<form action="{{ color_scheme.action }}"></form>',
            '<form action="{{ color_scheme.action }}" method="get"></form>',
            '<form action="{{ color_scheme.action }}x" method="post"></form>',
            '<form action="{{ color_scheme.back }}" method="post"></form>',
            '<form action="/color-scheme/x" method="post"></form>',
            # Something the reader types or picks.
            form % '<input name="back">', form % '<input type="text" name="back" value="{{ color_scheme.back }}">',
            form % "<textarea></textarea>", form % "<select></select>",
            form % '<input type="checkbox" name="scheme" value="dark">',
            # Something else about the reader or the blog.
            form % '<input type="hidden" name="q" value="{{ color_scheme.back }}">',
            form % '<input type="hidden" name="back" value="{{ query }}">',
            form % '<input type="hidden" name="back" value="//x.example/">',
            form % '<input type="hidden" name="back" value="https://x.example/">',
            form % '<input type="hidden" name="back" value="/{{ query }}">',
            # A button that does something else.
            form % "<button>x</button>", form % '<button name="scheme" value="{{ query }}">x</button>',
            form % '<button type="button" name="scheme" value="dark">x</button>',
            form % '<button name="other" value="dark">x</button>',
            # Fields that a browser adds to the form from elsewhere.
            form % back + '<input name="x" form="f">', form % '<form action="{{ nav.search }}"><input name="q"></form>',
            '<form action="{{ color_scheme.action }}" method="post">' + back,
        )

    def test_escaping(self):
        self.assertRefused(
            "{{ site.title|safe }}", "{{ post.title | safe }}", "{{ query|upper|safe }}",
            "{{ post.body_html ~ query|safe }}", "{% set x = site.title|safe %}",
            "{% filter safe %}{{ site.title }}{% endfilter %}",
            "{% autoescape false %}{{ site.title }}{% endautoescape %}",
            "<p class={{ post.title }}>x</p>",
        )

    def test_text_in_places_escaping_does_not_cover(self):
        self.assertRefused(
            "<style>a{color:{{ options.note }}}</style>", '<p style="color:{{ site.title }}">',
            "<style>a::before{content:'{{ t('x') }}'}</style>", '<a href="{{ options.note }}">x</a>',
            """<a href="{{ options['note'] }}">x</a>""",
        )

    def test_ordinary_templates_are_allowed(self):
        self.assertAllowed(
            "{{ post.body_html|safe }}", "{{- post.body_html | safe -}}", "{# https://x.example <script> #}",
            '<form action="{{ nav.search }}" method="get"><input type="search" name="q" value="{{ query }}"></form>',
            '<link rel="canonical" href="{{ canonical }}"><img src="{{ asset_url(\'a.png\') }}" alt="see https://x">',
            '<style>:root{--a:{{ options.accent }}}</style><p>{{ options.note }}</p>',
            '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"><use href="#a"/></svg>',
            '<a href="https://github.com/featherpost/featherpost">x</a> text https://x.example',
            "<p{% if a > b %} class=\"{{ 'x' if c else 'y' }}\"{% endif %}>x</p>",
        )

    def test_links_to_other_sites_are_reported(self):
        links = cs.template_problems('<a href="https://github.com/featherpost/x">a</a>\n<a href="https://x.example">b</a>')[1]
        self.assertEqual(links, [(2, "https://x.example")])
        self.assertTrue(cs.template_problems('<a href="https://github.com/featherpost.x.example">b</a>')[1])

    def test_line_numbers(self):
        self.assertEqual(cs.template_problems("{# a\nb #}\n{% if\n x %}<base>")[0][0][0], 4)


class Files(unittest.TestCase):
    def test_css(self):
        for css in ("a{background:url(https://x.example/a.png)}", "a{background:url( '//x.example/a.png')}",
                    '@import "HTTPS://x.example/a.css";', 'a{background:image-set("//x.example/a.png" 1x)}',
                    r"a{background:url(\68ttps://x.example/a)}", r"a{background:url(\2f\2fx.example/a)}",
                    r'a{background:url("https:\\\\x.example/a")}', "a{background:url(data:text/html,x)}",
                    'a{content:"/*";background:url(https://x.example/a);content:"*/"}'):
            with self.subTest(css):
                self.assertTrue(cs.css_problems(css))
        self.assertEqual(cs.css_problems("""a{background:url("fonts/a.woff2");content:"\\201C"}
            b{mask:url("data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22/%3E")}
            c{background:url(data:image/png;base64,ab//cd==)}"""), [])

    def test_svg(self):
        ns = '<svg xmlns="http://www.w3.org/2000/svg">'
        self.assertEqual(cs.svg_problems(ns + '<path d="M0 0"/></svg>'), [])
        for svg in (ns + "<script>1</script></svg>", ns + "<foreignObject/></svg>", ns + '<image href="//x.example/a"/></svg>',
                    '<!DOCTYPE svg [<!ENTITY a "b">]>' + ns + "</svg>", '<?xml-stylesheet href="a"?>' + ns + "</svg>"):
            with self.subTest(svg):
                self.assertTrue(cs.svg_problems(svg))

    def test_binaries(self):
        good = PNG + chunk(b"IHDR") + chunk(b"IEND")
        self.assertIsNone(cs.binary_problem(".png", good))
        self.assertIn("metadata", cs.binary_problem(".png", PNG + chunk(b"eXIf") + chunk(b"IEND")))
        self.assertIn("after its end", cs.binary_problem(".png", good + b"PK"))
        self.assertIn("damaged", cs.binary_problem(".png", PNG))
        self.assertIn("not a PNG", cs.binary_problem(".png", b"<html>"))
        self.assertIsNone(cs.binary_problem(".jpg", b"\xff\xd8\xff\xe0\x00\x02\xff\xda\xff\xd9"))
        self.assertIn("metadata", cs.binary_problem(".jpg", b"\xff\xd8\xff\xe1\x00\x02\xff\xda\xff\xd9"))
        self.assertIsNone(cs.binary_problem(".webp", b"RIFF" + struct.pack("<I", 12) + b"WEBPVP8 " + bytes(4)))
        self.assertIn("metadata", cs.binary_problem(".webp", b"RIFF" + struct.pack("<I", 12) + b"WEBPEXIF" + bytes(4)))
        self.assertIsNone(cs.binary_problem(".woff2", b"wOF2" + bytes(4) + struct.pack(">I", 48) + bytes(36)))
        self.assertTrue(cs.binary_problem(".woff2", b"<html>"))

    def test_theme_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            theme = Path(tmp, "themes", "demo")
            theme.mkdir(parents=True)
            (theme / "theme.toml").write_text('[[options]]\nkey = "note"\ntype = "text"\n')
            self.assertEqual(cs.check_theme(Path(tmp), "demo"), ([], []))
            (theme / "a.html").write_text("<p>a\u202eb</p>", encoding="utf-8")
            (theme / "b.html").write_text('<a href="{{ options.note }}">x</a>')
            (theme / "c.txt").symlink_to("/etc/hosts")
            errors = "\n".join(cs.check_theme(Path(tmp), "demo")[0])
            for text in ("U+202E", "text option", "symbolic links"):
                self.assertIn(text, errors)


class Rendered(unittest.TestCase):
    def test_pages(self):
        ok = '<link rel="canonical" href="https://blog.example.com/"><style>a{}</style>'
        self.assertEqual(check_rendered.page_problems("/", ok), [])
        video = '<iframe src="https://player.vimeo.com/video/1"></iframe>'
        self.assertEqual(check_rendered.page_problems("/posts/kitchen-sink", video), [])
        for html in (video, '<img src="https://x.example/a">', '<img src="https://blog.example.com.x.example/a">',
                     "<p>" + check_rendered.CANARY, "<style>a{color:fpx}</style>"):
            with self.subTest(html):
                self.assertTrue(check_rendered.page_problems("/", html))

    def test_every_choice_is_tried(self):
        sets = check_rendered.option_sets([
            {"key": "a", "type": "select", "default": "x", "choices": [{"value": "x"}, {"value": "y"}, {"value": "z"}]},
            {"key": "b", "type": "boolean", "default": True}, {"key": "c", "type": "text", "default": ""}])
        self.assertEqual([(s["a"], s["b"]) for s in sets], [("x", True), ("y", True), ("z", True), ("x", False)])


class Workflows(unittest.TestCase):
    GOOD = "on: pull_request\npermissions:\n  contents: read\n\njobs:\n  a:\n    steps:\n      - uses: actions/checkout@" + "a" * 40 + "\n"

    def test_workflows(self):
        self.assertEqual(cs.workflow_problems(self.GOOD), [])
        for bad in (self.GOOD.replace("a" * 40, "v7"), self.GOOD.replace("pull_request", "pull_request_target"),
                    self.GOOD.replace("contents: read", "contents: write"), self.GOOD.replace("read\n", "read\n  packages: write\n", 1),
                    self.GOOD + "      - run: echo ${{ github.event.pull_request.title }}\n"):
            with self.subTest(bad):
                self.assertTrue(cs.workflow_problems(bad))


if __name__ == "__main__":
    unittest.main()
