# Contributing

Issues and pull requests are welcome, in English or Vietnamese.

The repository currently holds themes maintained by the Featherpost project.
Submitting your own theme to a public catalog is planned but not open yet.
Until then, you can share a theme as a zip that others upload in their admin.

## Setup

Install the theme kit from a checkout of
[Featherpost](https://github.com/featherpost/featherpost) (Rust 1.100 or later):

```bash
cargo install --locked --path crates/fp-theme-kit
```

Then, in this repository:

```bash
fpost-theme dev themes/bep              # preview at http://127.0.0.1:4000/
fpost-theme check --strict themes/bep   # must pass, without warnings
```

What a theme may contain is defined by the
[theme contract](https://github.com/featherpost/featherpost/blob/main/docs/themes.md).
The [authoring guide](https://github.com/featherpost/featherpost/blob/main/docs/theme-authoring.md)
explains the workflow.

## Folder structure

```
.
├── README.md               for blog owners: the themes and how to install them
├── CONTRIBUTING.md         this file
├── SECURITY.md             how to report a security problem
├── CLAUDE.md               instructions for Claude Code
├── LICENSE                 AGPL-3.0-only
├── .github/                pull request template
├── dist/                   packed zips (local, ignored by git)
└── themes/
    └── <theme>/            one folder per theme, for example bep/ or phuot/
        ├── theme.toml          name, version, contract, licence, options
        ├── README.md           what the theme is for and its options
        ├── LICENSE             the theme's licence
        ├── locales/            en.toml and vi.toml, with the same keys
        ├── templates/
        │   ├── base.html       the frame every page shares
        │   ├── index.html      home page and the next pages of posts
        │   ├── post.html       one post
        │   ├── about.html      About page (optional)
        │   ├── tag.html, tags.html, search.html, 404.html
        │   └── _*.html         partials used by the templates above
        └── assets/
            ├── style.css
            ├── icon.svg        page icon when the blog has none
            ├── screenshot.png  picture on the theme's card, 1280 × 800
            └── fonts/          the theme's own fonts, each with its licence file
```

A theme's folder has the same name as `name` in `theme.toml`. Nearly everything in it
goes into the zip, so keep notes and design sources elsewhere.

## Contribution process

1. **Talk first** for a new theme or a large redesign: open an issue. A small
   fix can go straight to a pull request.
2. **Branch** from an up-to-date `main` (from your fork if you have no write
   access): `feat/<topic>`, `fix/<topic>`, `docs/<topic>` or `chore/<topic>`,
   for example `fix/bep-long-titles`.
3. **Change** one theme for one purpose, and preview it with `fpost-theme dev`.
4. **Check** it against the list below.
5. **Commit** with sign-off and push the branch.
6. **Open a pull request** to `main` and fill in the template. Use a draft while
   you are still working. Add before and after pictures for a visual change.
7. **Answer the review** with new commits on the same branch.

## Before you open a pull request

1. `fpost-theme check --strict themes/<theme>` passes for every theme you changed.
2. You looked at the home page, a post, `/posts/kitchen-sink`, `/tags`,
   `/search?q=ha+noi`, `/about` and the 404 page: at desktop and phone width,
   in light and dark mode, in English and Vietnamese.
3. Text stays readable with every colour option, and the menu works with the
   keyboard only.
4. `version` in `theme.toml` is raised if that version was already released:
   patch for a fix, minor for a new option or page part, major when an owner
   has to redo settings (an option removed or renamed).
5. `assets/screenshot.png` (1280 × 800) still matches the theme.
6. Fonts and images may be redistributed, and their licence files are included.

Commits follow [Conventional Commits](https://www.conventionalcommits.org/),
for example `fix(bep): keep long titles inside the ticket`. Keep one purpose
per pull request.

## Review and merge

Changes reach `main` only through a pull request; nobody pushes to it directly.
A maintainer merges when:

- `fpost-theme check --strict` passes for every changed theme. There is no CI
  here yet, so the maintainer runs it on the pull request's branch;
- the pages were looked at, not only checked;
- the version is raised where needed, and the licences are in order;
- review comments are resolved and the branch has no conflict with `main`.

A maintainer may merge their own pull request under the same conditions.

Merge with **squash** only. The pull request title becomes the commit on `main`,
so write it as a Conventional Commit line, and keep the `Signed-off-by` line in
the squashed message. Delete the branch afterwards.

Merging does not release a theme or change any blog: a blog gets the new version
only when its owner uploads the new zip. To undo a merged change, open a pull
request that reverts it; if the version was already released, raise it again.

## Sign-off and licence

Sign off each commit with `git commit -s`. This certifies the
[Developer Certificate of Origin](https://developercertificate.org/).
Contributions are licensed under `AGPL-3.0-only`, like the repository
([LICENSE](LICENSE)); bundled fonts keep their own licence.

This project follows Featherpost's
[code of conduct](https://github.com/featherpost/featherpost/blob/main/CODE_OF_CONDUCT.md).
