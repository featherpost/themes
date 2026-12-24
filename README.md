# Featherpost themes

[Tiếng Việt](README.vi.md)

Themes for [Featherpost](https://github.com/featherpost/featherpost). Each folder in `themes/` is one theme. See and try them at **<https://featherpost.github.io/themes/en/>**.

| Theme | Made for | What sets it apart |
|---|---|---|
| [`phuot`](themes/phuot/) | Travel and road trip blogs | The blog's name brushed over the cover, a trail linking the posts, tags as stickers |
| [`bep`](themes/bep/) | Food and drink blogs | New posts as order tickets, older ones as a menu, tags as plates |

![Phượt](themes/phuot/assets/screenshot.png)

![Bếp](themes/bep/assets/screenshot.png)

## Install

In the admin, open Blog › Theme › Theme store and press Install (Featherpost 0.4.0-rc.9 or later).

With an older Featherpost, download the zip from [Releases](https://github.com/featherpost/themes/releases), or pack the theme yourself if it is not there yet (see below). Then open Blog › Theme in the admin, upload the zip and activate it.

## Edit and pack

You need Rust 1.100 or later and Python 3.11 or later.

```bash
scripts/install-kit.sh                          # installs fpost-theme
fpost-theme dev themes/phuot                    # preview at http://127.0.0.1:4000/
scripts/test.sh phuot                           # runs the tests
mkdir -p dist
fpost-theme pack themes/phuot --out dist        # dist/phuot-<version>.zip
```

When you change a theme, raise `version` in its `theme.toml` before packing.

## Documentation

- [Contributing](CONTRIBUTING.md): folder structure, contribution process, tests and merging
- [Theme guide](THEME-GUIDE.md): what makes a theme here, and the conventions for options, text, style and accessibility
- [Security policy](SECURITY.md) and [security guide with checklists](SECURITY-GUIDE.md)
- [Theme contract](https://github.com/featherpost/featherpost/blob/main/docs/themes.md) and [authoring guide](https://github.com/featherpost/featherpost/blob/main/docs/theme-authoring.md)

## License

AGPL-3.0-only (see [`LICENSE`](LICENSE)). Bundled fonts: SIL Open Font License 1.1, with the licence files in each theme's `assets/fonts/`.
