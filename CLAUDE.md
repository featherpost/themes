# CLAUDE.md

Themes for [Featherpost](https://github.com/featherpost/featherpost), and the
place its theme market will be built.

**State:** six themes in `themes/`: `bep`, `phuot`, `the-nhan-vien`, `ho-so`,
`cong-so` and `lich-bloc`. `catalog/` lists the versions offered by the store in Featherpost's admin; `scripts/build_store.py`
and `.github/workflows/store.yml` publish it, signed, together with the website
(`website/`, `scripts/build_site.py`; pictures by `scripts/shoot_site.py`, see
CONTRIBUTING.md). Community themes are not built. Designs are in
`docs/superpowers/specs/`; check their status lines before building from them.

`docs/` is local only: it is ignored by git and may be missing in a fresh
clone. Never commit it (no `git add -f`), and do not link to it from committed
files such as the README.

## Commands

`scripts/install-kit.sh` installs `fpost-theme` from the Featherpost commit in
`scripts/featherpost-ref`, the one CI uses.

```bash
fpost-theme dev themes/phuot --lang vi   # http://127.0.0.1:4000/, options at /_kit
scripts/test.sh phuot                    # all CI tests; no name = every theme
fpost-theme check --strict themes/phuot  # the admin upload's checks only
mkdir -p dist && fpost-theme pack themes/phuot --out dist   # dist/<name>-<version>.zip
```

`scripts/test.sh` adds the repository's rules (`scripts/check_repo.py`), the
conventions of [THEME-GUIDE.md](THEME-GUIDE.md) (`check_conventions.py`) and the
security checks (`check_security.py` on sources, `check_rendered.py` on rendered
pages), tested in `tests/`. A new security rule needs a test with the attack it
refuses and a line in [SECURITY-GUIDE.md](SECURITY-GUIDE.md); never loosen a rule
to make a theme pass. A tag `<name>-vX.Y.Z` on `main` publishes a release; tag only when
asked. A change of `catalog/` or `website/` on `main` publishes the store to
every blog and the website.

After a visual change, look at the pages in `fpost-theme dev`: the tests prove
that a theme renders, not that it looks right. Include `/posts/kitchen-sink`, a
phone width, light and dark mode (every theme uses CSS `light-dark()`), both
languages and every `palette` value.

## Layout

One folder per theme, `themes/<name>/`, named as in its `theme.toml`:
`theme.toml`, `README.md`, `LICENSE`, `locales/{en,vi}.toml`, `templates/`,
`assets/`. `dist/` holds packed zips and is ignored by git.

Everything in a theme folder is packed, except names starting with `.` and a
few system files. Keep notes, sources and market data out of theme folders:
the check refuses files that are not on the contract's list.

## Rules

The contract is Featherpost's
[docs/themes.md](https://github.com/featherpost/featherpost/blob/main/docs/themes.md)
(a sibling checkout, when present: `../featherpost/docs/themes.md`). Read it
before editing templates. The points that are easiest to break:

- No JavaScript: no `<script>`, no `on…=` attribute, no `.js` file. Use
  `<details>` for menus.
- Nothing loaded from another origin. Link assets with `asset_url()`.
- Undefined variables are errors. Guard optional values with `{% if %}`.
- Only `post.body_html` may be printed with `|safe`.
- All visible text comes from `t()`, with the same keys in `en` and `vi`.
- Only `color` options may go inside `<style>` or a `style` attribute.
- Do not ship the ten catalog fonts. Read `--font-heading`, `--font-body` and
  `--font-scale` with fallbacks. Any other font needs its licence file beside it.
- A released `(name, version)` never changes: bump `version` in `theme.toml`
  for every change to a released theme. A theme's `name` never changes either,
  because blogs save its options under that name.

## Conventions

- Read [THEME-GUIDE.md](THEME-GUIDE.md) before you make or restyle a theme.
- Conventional Commits, scoped by theme: `fix(bep): …`. Sign off with
  `git commit -s` (DCO).
- The root files are in English. `README.vi.md` mirrors `README.md` in
  Vietnamese: change both together. Each theme's own README is for blog owners
  and is written in Vietnamese first.
- Work on a branch (`feat/…`, `fix/…`, `docs/…`, `chore/…`) and open a pull
  request to `main`; squash merge only. The folder structure, the contribution
  process and the merge conditions are in [CONTRIBUTING.md](CONTRIBUTING.md).
