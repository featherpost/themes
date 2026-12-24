#!/usr/bin/env python3
"""Takes the website's pictures of a theme: every colour set, light and dark, at
desktop and phone size, from `fpost-theme dev`.

Usage: scripts/shoot_site.py THEME ...

Writes website/img/<theme>/<set>[-dark][-phone].webp. The sample blog gets the
name, posts and photos of website/demo/<theme>.toml, <theme>.webp (cover) and
<theme>-post.webp (posts) when they exist.
Look at the pictures before you commit them. Runs on a maintainer's computer, not
in CI. Needs Chrome, Chromium, Edge or Brave (BROWSER names another one) and
Python 3.11 or later, no packages. FPOST_THEME names another fpost-theme binary.
"""

import base64
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import tomllib
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BROWSERS = [
    "google-chrome", "chromium", "chromium-browser", "microsoft-edge", "brave-browser",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
]
# suffix: width, height, scale
SCREENS = {"": (1280, 800, 1), "-phone": (390, 780, 1.5)}

# Replaces the sample blog's texts and pictures. The theme itself is untouched.
FILL = """(async demo => {
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let node; (node = walk.nextNode());) {
    node.data = node.data.replaceAll('Sổ tay <Featherpost>', demo.title)
      .replaceAll('Ghi chép & thử nghiệm', demo.description)
      .replace(/Bài viết <số (\\d+)>/g, (_, n) => demo.posts[(n - 1) % demo.posts.length]);
  }
  let cover = true; // the first picture that is no logo
  for (const img of document.images) {
    const logo = /logo/.test(img.currentSrc || img.src);
    img.removeAttribute('srcset');
    img.src = logo ? demo.logo : cover ? demo.cover : demo.post;
    if (logo) continue;
    cover = false;
    img.style.objectFit = 'cover';
  }
  await Promise.all([...document.images].map(i => i.decode()));
})(DEMO)"""


class Browser:
    """A headless browser, driven by the DevTools protocol over a pipe."""

    def __init__(self, program, profile):
        read_in, self.write = os.pipe()
        self.read, write_out = os.pipe()
        self.process = subprocess.Popen(
            ["sh", "-c", f'exec "$0" "$@" 3<&{read_in} 4>&{write_out}', program, "--headless=new",
             "--remote-debugging-pipe", f"--user-data-dir={profile}", "--no-first-run", "--hide-scrollbars", "about:blank"],
            pass_fds=(read_in, write_out), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        os.close(read_in)
        os.close(write_out)
        self.buffer, self.id, self.session = b"", 0, None
        target = self.call("Target.createTarget", url="about:blank")["targetId"]
        self.session = self.call("Target.attachToTarget", targetId=target, flatten=True)["sessionId"]
        self.call("Page.enable")

    def message(self):
        while b"\0" not in self.buffer:
            data = os.read(self.read, 1 << 20)
            if not data:
                sys.exit("error: the browser stopped")
            self.buffer += data
        text, self.buffer = self.buffer.split(b"\0", 1)
        return json.loads(text)

    def call(self, method, **params):
        self.id += 1
        request = {"id": self.id, "method": method, "params": params}
        if self.session:
            request["sessionId"] = self.session
        data = json.dumps(request).encode() + b"\0"
        while data:
            data = data[os.write(self.write, data):]
        while (reply := self.message()).get("id") != self.id:
            pass
        if "error" in reply:
            sys.exit(f"error: {method}: {reply['error']['message']}")
        return reply["result"]

    def run(self, script):
        reply = self.call("Runtime.evaluate", expression=script, awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in reply:
            sys.exit(f"error: in the page: {reply['exceptionDetails']}")

    def shoot(self, url, screen, dark, fill):
        width, height, scale = screen
        self.call("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=scale, mobile=width < 800)
        self.call("Emulation.setEmulatedMedia", features=[{"name": "prefers-color-scheme", "value": "dark" if dark else "light"}])
        self.call("Page.navigate", url=url)
        while self.message().get("method") != "Page.loadEventFired":
            pass
        if fill:
            self.run(fill)
        self.run("document.fonts.ready.then(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))))")
        return base64.b64decode(self.call("Page.captureScreenshot", format="webp", quality=80)["data"])

    def close(self):
        self.process.terminate()
        self.process.wait()


def data_url(file, mime):
    return f"data:{mime};base64,{base64.b64encode(file.read_bytes()).decode()}"


def demo_script(theme):
    file = ROOT / "website/demo" / f"{theme}.toml"
    if not file.is_file():
        return None
    demo = tomllib.loads(file.read_text(encoding="utf-8"))
    demo["cover"] = data_url(file.with_suffix(".webp"), "image/webp")
    demo["post"] = data_url(file.with_name(f"{theme}-post.webp"), "image/webp")
    demo["logo"] = data_url(ROOT / "themes" / theme / "assets/icon.svg", "image/svg+xml")
    return FILL.replace("(DEMO)", f"({json.dumps(demo)})")


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def palettes(theme):
    manifest = tomllib.loads((ROOT / "themes" / theme / "theme.toml").read_text(encoding="utf-8"))
    for option in manifest.get("options", []):
        if option["key"] == "palette":
            return [c["value"] for c in option["choices"] if c["value"] != "custom"]
    return []


def shoot(theme, browser):
    site = f"http://127.0.0.1:{free_port()}"
    kit = os.environ.get("FPOST_THEME", "fpost-theme")
    server = subprocess.Popen([kit, "dev", ROOT / "themes" / theme, "--lang", "vi", "--bind", site.removeprefix("http://")],
                              stdout=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(site, timeout=5).close()
                break
            except OSError:
                time.sleep(0.1)
        else:
            sys.exit("error: fpost-theme dev does not answer")
        out = ROOT / "website/img" / theme
        out.mkdir(parents=True, exist_ok=True)
        for old in out.glob("*.webp"):
            old.unlink()
        fill = demo_script(theme)
        for look in palettes(theme) or ["default"]:
            query = {"lang": "vi", "branding": "on"} | ({"opt.palette": look} if look != "default" else {})
            urllib.request.urlopen(f"{site}/_kit/set?{urllib.parse.urlencode(query)}", timeout=5).close()
            for suffix, screen in SCREENS.items():
                for dark in (False, True):
                    name = f"{look}{'-dark' if dark else ''}{suffix}.webp"
                    (out / name).write_bytes(browser.shoot(site + "/", screen, dark, fill))
        print(f"OK: {len(list(out.iterdir()))} pictures in {out.relative_to(ROOT)}")
    finally:
        server.terminate()
        server.wait()


def main(themes):
    for theme in themes:
        if not re.fullmatch(r"[a-z0-9-]{1,40}", theme) or not (ROOT / "themes" / theme / "theme.toml").is_file():
            sys.exit(f"error: there is no themes/{theme}/")
    if not themes:
        sys.exit("usage: scripts/shoot_site.py THEME ...")
    names = [os.environ["BROWSER"]] if "BROWSER" in os.environ else BROWSERS
    program = next((p for p in map(shutil.which, names) if p), None)
    if not program:
        sys.exit("error: no browser found; set BROWSER to a Chrome, Chromium, Edge or Brave program")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        browser = Browser(program, profile)
        try:
            for theme in themes:
                shoot(theme, browser)
        finally:
            browser.close()


if __name__ == "__main__":
    main(sys.argv[1:])
