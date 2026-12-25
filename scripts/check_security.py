#!/usr/bin/env python3
"""Security checks of theme sources and of this repository's workflows.

Usage: scripts/check_security.py [THEME ...]     (default: every theme)

What each rule is for: SECURITY-GUIDE.md. These checks catch mistakes and
common tricks; they do not replace the review. Python 3.11 or later, no packages.
"""

import re
import struct
import sys
import tomllib
from html.parser import HTMLParser
from pathlib import Path

NAMESPACES = re.compile(r"http://www\.w3\.org/(?:2000/svg|1999/xlink|1999/xhtml)(?![\w/.-])")
# An address on another site: a scheme anywhere, or // where a value starts.
EXTERNAL = re.compile(r"""(?:(?:https?|wss?|ftp):|(?:^|(?<=[\s,"'(=]))//)[^\s"'<>)]*""", re.I)
BAD_SCHEME = re.compile(r"(?:javascript|vbscript|file|blob):|data:(?!image/)", re.I)
INVISIBLE = re.compile("[\u200b\u200e\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff\u00ad]")

FORBIDDEN_TAGS = {"script", "iframe", "frame", "frameset", "object", "embed", "applet", "base", "portal", "foreignobject"}
FORBIDDEN_INPUTS = {"password", "email", "tel", "file", "image"}
LINK_RELS = {"canonical", "alternate", "icon", "apple-touch-icon", "mask-icon", "stylesheet", "preload", "next", "prev", "license"}
TEXT_ATTRIBUTES = {"alt", "title", "aria-label", "aria-description", "placeholder"}
URL_ATTRIBUTES = {"href", "src", "srcset", "action", "poster", "background", "xlink:href"}
PROJECT_LINK = re.compile(r"https://github\.com/featherpost(?:/|$)")

JINJA = re.compile(r"\{#.*?#\}|\{\{(.*?)\}\}|\{%(.*?)%\}", re.S)
STRING = re.compile(r""""((?:\\.|[^"\\])*)"|'((?:\\.|[^'\\])*)'""", re.S)
MARK = re.compile("\ue000(\\d+)\ue001")  # stands for an expression {{ … }}


def normalise(value):
    """A URL as a browser reads it: no control characters, \\ as /."""
    return re.sub(r"[\x00-\x1f]", "", value).replace("\\", "/").strip()


def external(value):
    return [m.group() for m in EXTERNAL.finditer(NAMESPACES.sub("", normalise(value)))]


def decode_css(text):
    """Resolves escapes, so \\68ttps reads https."""

    def char(m):
        if not m.group(1):
            return m.group(2)
        code = int(m.group(1), 16)
        return chr(code) if 0 < code < 0x110000 and not 0xD800 <= code < 0xE000 else "\ufffd"

    return re.sub(r"\\(?:([0-9a-fA-F]{1,6})\s?|(\n|.))", char, text)


def css_problems(text):
    text = decode_css(text)
    found = [f"loads from another site: {u}" for u in external(text)]
    return found + [f"address not allowed: {m.group()}" for m in BAD_SCHEME.finditer(normalise(text))]


class Markup(HTMLParser):
    """Collects problems of an HTML or SVG document.

    `expressions` are the template's {{ … }}, marked in the text. `hosts` are
    addresses the page may load from (rendered sample pages only)."""

    def __init__(self, expressions=(), text_options=(), hosts=(), frames=False):
        super().__init__(convert_charrefs=True)
        self.expressions, self.text_options = expressions, text_options
        self.hosts, self.frames = hosts, frames
        self.problems, self.links, self.in_style = [], [], False
        self.form = None  # the open form: "search", "scheme" or "other"

    def problem(self, message):
        self.problems.append((self.getpos()[0], MARK.sub("{{…}}", message)))

    def owner_text(self, value):
        """The first expression in `value` that is free text, or None."""
        for m in MARK.finditer(value):
            source = self.expressions[int(m.group(1))]
            if any(re.search(rf"\boptions\s*(?:\.\s*{o}\b|\[\s*['\"]{o}['\"])", source) for o in self.text_options):
                return source.strip()
        return None

    def style(self, css):
        for p in css_problems(css):
            self.problem(p)
        for m in MARK.finditer(css):
            source = self.expressions[int(m.group(1))]
            if self.owner_text(m.group()) or re.search(r"\b(?:site|post|posts|lead|tag|tags|query|about)\b\s*[.\[]|\bt\s*\(", source):
                self.problem(f"text inside a style is not safe: {{{{{source}}}}}")

    def handle_starttag(self, tag, attrs):
        attrs = [(k, v or "") for k, v in attrs]
        values = dict(attrs)
        if tag in FORBIDDEN_TAGS and not (tag == "iframe" and self.frames):
            self.problem(f"<{tag}> is not allowed")
        if tag == "meta" and "http-equiv" in values:
            self.problem("<meta http-equiv> is not allowed")
        if tag == "link":
            for rel in values.get("rel", "").lower().split():
                if rel not in LINK_RELS:
                    self.problem(f'<link rel="{rel}"> is not allowed')
        if tag == "form":
            self.open_form(values)
        elif self.form == "scheme":
            self.scheme_control(tag, values)
        if "form" in values:
            self.problem("attribute form= is not allowed: it adds a field to a form elsewhere on the page")
        if tag == "input" and values.get("type", "text").lower() in FORBIDDEN_INPUTS:
            self.problem(f'<input type="{values["type"]}"> is not allowed: a theme must not ask for personal data')
        if re.search("=\\s*\ue000", self.get_starttag_text() or ""):
            self.problem("put quotes around an attribute that holds {{ … }}")

        for name, value in attrs:
            if name.startswith("on"):
                self.problem(f"event handler {name}= is not allowed")
            elif name in ("ping", "srcdoc", "formaction"):
                self.problem(f"attribute {name}= is not allowed")
            elif name == "style":
                self.style(value)
            elif name not in TEXT_ATTRIBUTES and not name.startswith("xmlns"):
                self.address(tag, name, value)
        if tag == "style":
            self.in_style = True

    handle_startendtag = handle_starttag

    def expression(self, value):
        """The template's expression when `value` is nothing else, else `value`."""
        m = MARK.fullmatch(value.strip())
        return self.expressions[int(m.group(1))].strip(" -+\n") if m else value

    def open_form(self, values):
        """Two forms exist: the search and the light/dark button."""
        if self.form:
            self.problem("a form inside a form is not allowed")
        method, target = values.get("method", "get").lower(), self.expression(values.get("action", ""))
        self.form = "other"
        if target in ("color_scheme.action", "/color-scheme"):
            self.form = "scheme"
            if method != "post":
                self.problem("the light/dark form must use POST")
        elif target not in ("nav.search", "/search"):
            self.problem(f"a form may only go to nav.search or color_scheme.action, not {target!r}")
        elif method != "get":
            self.problem("the search form must use GET")
        else:
            self.form = "search"

    def scheme_control(self, tag, values):
        """The light/dark form sends the choice and the page to return to, nothing the reader typed."""
        kind, name, value = values.get("type", "").lower(), values.get("name"), values.get("value", "")
        if tag == "input":
            back = self.expression(value)
            own_page = back == "color_scheme.back" or re.match(r"/(?![/\\])", back) and not MARK.search(back)
            if kind != "hidden" or name != "back" or not own_page:
                self.problem('the light/dark form may only hold <input type="hidden" name="back" value="{{ color_scheme.back }}">')
        elif tag == "button":
            if kind not in ("", "submit") or name != "scheme" or value not in ("light", "dark"):
                self.problem('a button of the light/dark form must be name="scheme" with the value light or dark')
        elif tag in ("select", "textarea"):
            self.problem(f"<{tag}> is not allowed in the light/dark form")

    def address(self, tag, name, value):
        url = normalise(value)
        if name in URL_ATTRIBUTES:
            if BAD_SCHEME.search(url):
                self.problem(f"address not allowed: {url[:80]}")
            if source := self.owner_text(value):
                self.problem(f"a text option is not safe as an address: {{{{{source}}}}}")
        for found in external(value):
            if tag == "a" and name == "href":
                if not PROJECT_LINK.match(found):
                    self.links.append((self.getpos()[0], found))
            elif not any(re.match(rf"https://{re.escape(h)}(?:[/?#]|$)", found, re.I) for h in self.hosts):
                self.problem(f"loads from another site: {found}")

    def handle_endtag(self, tag):
        if tag == "style":
            self.in_style = False
        if tag == "form":
            self.form = None

    def close(self):
        super().close()
        if self.form:
            self.problem("a form must end in the file it starts in")

    def handle_data(self, data):
        if self.in_style:
            self.style(data)


def parse(text, **kwargs):
    parser = Markup(**kwargs)
    parser.feed(text)
    parser.close()
    return parser


def template_problems(text, text_options=()):
    """(problems, links to other sites) of a template, both as (line, message)."""
    problems, expressions = [], []

    def replace(m):
        line = text.count("\n", 0, m.start()) + 1
        source = m.group(1) if m.group(1) is not None else m.group(2)
        newlines = "\n" * m.group().count("\n")
        if source is None:  # a comment
            return newlines
        bare = STRING.sub('""', source)
        if re.search(r"\|\s*safe\b|\bfilter\s+safe\b", bare) and not re.fullmatch(r"[-+]?\s*post\.body_html\s*\|\s*safe\s*[-+]?", source):
            problems.append((line, "only post.body_html may be marked |safe"))
        if re.search(r"\bautoescape\b", bare):
            problems.append((line, "autoescape must stay on"))
        strings = "".join(a or b for a, b in STRING.findall(source))
        for url in external(strings):
            problems.append((line, f"address of another site in an expression: {url}"))
        if BAD_SCHEME.search(normalise(strings)):
            problems.append((line, "address not allowed in an expression"))
        if m.group(1) is None:
            return newlines
        expressions.append(source)
        return f"\ue000{len(expressions) - 1}\ue001{newlines}"

    markup = parse(JINJA.sub(replace, text), expressions=expressions, text_options=text_options)
    return problems + markup.problems, markup.links


def svg_problems(text):
    problems = parse(text).problems
    if re.search(r"<!DOCTYPE|<!ENTITY|<\?xml-stylesheet", text, re.I):
        problems.append((1, "DOCTYPE, ENTITY and xml-stylesheet are not allowed in an SVG"))
    return problems


def binary_problem(suffix, data):
    """Is the file what its name says, with nothing hidden or personal in it?"""
    if suffix == ".png":
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            return "is not a PNG file"
        at = 8
        while at + 12 <= len(data):
            size, kind = struct.unpack(">I4s", data[at : at + 8])
            if kind in (b"eXIf", b"tEXt", b"iTXt", b"zTXt"):
                return f"has metadata ({kind.decode()}): remove it"
            at += 12 + size
            if kind == b"IEND":
                return None if at == len(data) else "has data after its end"
        return "is a damaged PNG file"
    if suffix == ".jpg":
        if not data.startswith(b"\xff\xd8\xff"):
            return "is not a JPEG file"
        at = 2
        while at + 4 <= len(data) and data[at] == 0xFF and data[at + 1] != 0xDA:
            if data[at + 1] in (0xE1, 0xED, 0xFE):
                return "has metadata (EXIF, XMP, IPTC or a comment): remove it"
            at += 2 + struct.unpack(">H", data[at + 2 : at + 4])[0]
        return None if data.endswith(b"\xff\xd9") else "has data after its end"
    if suffix == ".webp":
        if data[:4] != b"RIFF" or data[8:12] != b"WEBP":
            return "is not a WebP file"
        if struct.unpack("<I", data[4:8])[0] + 8 != len(data):
            return "has data after its end"
        at = 12
        while at + 8 <= len(data):
            kind, size = struct.unpack("<4sI", data[at : at + 8])
            if kind in (b"EXIF", b"XMP "):
                return "has metadata (EXIF or XMP): remove it"
            at += 8 + size + size % 2
        return None
    if suffix == ".woff2":
        if data[:4] != b"wOF2" or len(data) < 48:
            return "is not a WOFF2 file"
        return None if struct.unpack(">I", data[8:12])[0] == len(data) else "has a wrong length"
    return None


def check_theme(root, folder):
    """(errors, notes for the reviewer) of one theme."""
    theme = root / "themes" / folder
    errors, notes = [], []
    text_options = []
    try:
        manifest = tomllib.loads((theme / "theme.toml").read_text(encoding="utf-8"))
        text_options = [str(o["key"]) for o in manifest.get("options", []) if o.get("type") == "text"]
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        errors.append(f"themes/{folder}/theme.toml: cannot read the options: {e!r}")

    for file in sorted(theme.rglob("*")):
        path = file.relative_to(root)
        if file.is_symlink():
            errors.append(f"{path}: symbolic links are not allowed")
            continue
        if not file.is_file():
            continue
        data, suffix = file.read_bytes(), file.suffix.lower()
        if problem := binary_problem(suffix, data):
            errors.append(f"{path}: {problem}")
        if suffix in (".png", ".jpg", ".webp", ".woff2"):
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            errors.append(f"{path}: is not UTF-8 text")
            continue
        found, links = [], []
        for m in INVISIBLE.finditer(text):
            found.append((text.count("\n", 0, m.start()) + 1, f"invisible character U+{ord(m.group()):04X}"))
        if suffix == ".html":
            problems, links = template_problems(text, text_options)
            found += problems
        elif suffix == ".svg":
            found += svg_problems(text)
        elif suffix == ".css":
            found += [(None, p) for p in css_problems(text)]
        errors += [f"{path}:{line}: {m}" if line else f"{path}: {m}" for line, m in found]
        notes += [f"{path}:{line}: links to {url}" for line, url in links]
    return errors, notes


def workflow_problems(text):
    problems = []
    if re.search(r"\b(?:pull_request_target|workflow_run)\b", text):
        problems.append("pull_request_target and workflow_run are not allowed: they give submitted code our token")
    for action in re.findall(r"^\s*(?:-\s*)?uses:\s*(\S+)", text, re.M):
        if not re.fullmatch(r"[\w./-]+@[0-9a-f]{40}", action):
            problems.append(f"pin {action} to a full commit SHA")
    if not re.search(r"^permissions:\n  contents: read\n(?! )", text, re.M):
        problems.append("set the top-level permissions to contents: read only")
    if re.search(r"\$\{\{[^}]*(?:github\.event\.|github\.head_ref)", text):
        problems.append("text from a pull request must not go into a workflow expression")
    return problems


def check_workflows(root):
    errors = []
    for file in sorted((root / ".github" / "workflows").glob("*.y*ml")):
        errors += [f"{file.relative_to(root)}: {p}" for p in workflow_problems(file.read_text(encoding="utf-8"))]
    ref = (root / "scripts" / "featherpost-ref").read_text(encoding="utf-8")
    if not re.fullmatch(r"[0-9a-f]{40}\n", ref):
        errors.append("scripts/featherpost-ref: must be one full commit SHA")
    return errors


def main(names):
    root = Path(__file__).resolve().parent.parent
    names = names or sorted(p.name for p in (root / "themes").iterdir() if p.is_dir())
    errors = check_workflows(root)
    for name in names:
        found, notes = check_theme(root, name)
        errors += found
        for n in notes:
            print(f"review: {n}")
    for e in errors:
        print(f"error: {e}")
    if errors:
        sys.exit(1)
    print(f"OK: security of the sources ({', '.join(names)})")


if __name__ == "__main__":
    main(sys.argv[1:])
