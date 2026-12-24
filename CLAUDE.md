# CLAUDE.md

Themes for [Featherpost](https://github.com/featherpost/featherpost), and the
place its theme market will be built.

**State:** two themes, `themes/bep/` and `themes/phuot/`. The market (catalog, website,
in-admin store) is not built. Its proposed design is in
`docs/superpowers/specs/2026-12-24-theme-market-design.md`; check its status
line before building from it.

`docs/` is local only: it is ignored by git and may be missing in a fresh
clone. Never commit it (no `git add -f`), and do not link to it from committed
files such as the README.

## Commands

`fpost-theme` comes from a Featherpost checkout:
`cargo install --locked --path crates/fp-theme-kit`.

```bash
fpost-theme dev themes/phuot --lang vi    # http://127.0.0.1:4000/, options at /_kit
fpost-theme check --strict themes/phuot   # the admin upload's checks; must pass
mkdir -p dist && fpost-theme pack themes/phuot --out dist   # dist/<name>-<version>.zip
```

There is no other build step or test suite. After a visual change, look at the
pages in `fpost-theme dev`: `check` proves that a theme renders, not that it
looks right. Include `/posts/kitchen-sink`, a phone width, light and dark mode
(both themes use CSS `light-dark()`), both languages and every `palette` value.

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

- Conventional Commits, scoped by theme: `fix(bep): …`. Sign off with
  `git commit -s` (DCO).
- The root policy files are in English. `README.md` and
  each theme's README are for blog owners and are written in Vietnamese first.
- Work on a branch (`feat/…`, `fix/…`, `docs/…`, `chore/…`) and open a pull
  request to `main`; squash merge only. The folder structure, the contribution
  process and the merge conditions are in [CONTRIBUTING.md](CONTRIBUTING.md).
