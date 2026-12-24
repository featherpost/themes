# Contributing

Issues and pull requests are welcome, in English or Vietnamese.

The repository currently holds themes maintained by the Featherpost project.
Submitting your own theme to a public catalog is planned but not open yet.
Until then, you can share a theme as a zip that others upload in their admin.

## Setup

You need Rust 1.100 or later and Python 3.11 or later. Install the theme kit at
the version CI uses, then preview and test:

```bash
scripts/install-kit.sh           # installs fpost-theme
fpost-theme dev themes/bep       # preview at http://127.0.0.1:4000/
scripts/test.sh bep              # the tests of a pull request; no name = every theme
```

What a theme may contain is defined by the
[theme contract](https://github.com/featherpost/featherpost/blob/main/docs/themes.md).
The [authoring guide](https://github.com/featherpost/featherpost/blob/main/docs/theme-authoring.md)
explains the workflow. [THEME-GUIDE.md](THEME-GUIDE.md) says what makes a theme here
and holds the conventions; read it before you start one.

## Folder structure

```
.
├── README.md               for blog owners: the themes and how to install them
├── README.vi.md            the same in Vietnamese
├── CONTRIBUTING.md         this file
├── THEME-GUIDE.md          what makes a theme here, and the conventions
├── SECURITY.md             how to report a security problem
├── SECURITY-GUIDE.md       security rules and checklists
├── CLAUDE.md               instructions for Claude Code
├── LICENSE                 AGPL-3.0-only
├── .github/                pull request template, test and release workflows
├── catalog/                what the theme store and the website list, one file per theme
├── website/                styles, fonts and pictures of the website, and its demo blogs
├── scripts/                test.sh, install-kit.sh and the repository's checks
├── tests/                  tests of those checks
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

1. **Talk first** for a new theme or a large redesign: open an issue that says
   what [the theme guide](THEME-GUIDE.md#10-the-life-of-a-theme) asks for. A small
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

1. `scripts/test.sh` passes (see [Tests](#tests)).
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

## Tests

`scripts/test.sh` runs the same tests as GitHub does on every pull request:

- **Featherpost's own check**, `fpost-theme check --strict`: the files, options
  and strings are valid, there is no script, and every sample page renders in
  both languages. A theme that passes is one the admin accepts.
- **The rules of this repository**, `scripts/check_repo.py`: the folder is named
  as the theme; a released version is not changed without raising `version`; the
  screenshot is 1280 × 800; and each font has `OFL-<family>.txt` or
  `LICENSE-<family>.txt` beside it, where the font's file name starts with
  `<family>`.
- **The conventions**, `scripts/check_conventions.py`: shared option names, string
  keys, dark mode, focus, the owner's fonts, weight and README, as marked **[T]** in
  [THEME-GUIDE.md](THEME-GUIDE.md).
- **Security**, `scripts/check_security.py` on the sources and
  `scripts/check_rendered.py` on every sample page as rendered, with every
  choice of every option. The rules are in [SECURITY-GUIDE.md](SECURITY-GUIDE.md).

They cannot tell whether a theme looks right, so the pages still need a look.

`scripts/featherpost-ref` names the Featherpost commit the kit is built from.
Raise it in a pull request of its own.

## Review and merge

Changes reach `main` only through a pull request; nobody pushes to it directly.
A maintainer merges when:

- the `themes` check is green on the pull request;
- the reviewer's checklist in [SECURITY-GUIDE.md](SECURITY-GUIDE.md#checklist-reviewer)
  is done;
- the pages were looked at, not only checked, and follow
  [THEME-GUIDE.md](THEME-GUIDE.md) (a new theme: its whole checklist);
- the version is raised where needed, and the licences are in order;
- review comments are resolved and the branch has no conflict with `main`.

A maintainer may merge their own pull request under the same conditions.

Merge with **squash** only. The pull request title becomes the commit on `main`,
so write it as a Conventional Commit line, and keep the `Signed-off-by` line in
the squashed message. Delete the branch afterwards.

Merging does not release a theme or change any blog: a blog gets the new version
only when its owner uploads the new zip. To undo a merged change, open a pull
request that reverts it; if the version was already released, raise it again.

## Releases

After the merge, a maintainer tags the commit on `main` with the theme's name
and version:

```bash
git switch main && git pull
git tag bep-v1.0.1 && git push origin bep-v1.0.1
```

GitHub tests the theme again, packs it and publishes the zip with its SHA-256
on the [releases page](https://github.com/featherpost/themes/releases). It
refuses a tag that is not on `main` or does not match `theme.toml`. Never move
or reuse a tag: to fix a release, raise the version.

## The theme store

Featherpost's admin lists the themes of `catalog/` and installs them. A release
is not in the store until its version is listed there:

1. Release the version (above), and copy its SHA-256 from the release.
2. Open a pull request that adds it **on top** of `[[versions]]` in
   `catalog/<theme>.toml`. The test downloads the release and refuses another hash.
   When the look changed, take [the website's pictures](#the-website) again in the
   same pull request.
3. After the merge, the `Store` workflow builds the index, signs it and publishes
   it with the website. Blogs see it within an hour, or at once with Refresh.

To withdraw a version, set `yanked = true` in its entry. The store stops
offering it and warns blogs that have it. Never delete an entry.

Only themes of this project are listed for now.

## The website

<https://featherpost.github.io/themes/> shows the themes the store offers, in
Vietnamese and, below `en/`, in English. `scripts/build_site.py` writes it from the
store, `catalog/` and `website/`; the `Store` workflow publishes both together.
Versions, sizes and colour sets come from the released zips, so only the pictures
are made by hand:

```bash
scripts/shoot_site.py bep          # website/img/bep/: every set, light and dark, desktop and phone
```

It needs `fpost-theme` and Chrome, Chromium, Edge or Brave. Run it on the released
source and look at the pictures before you commit them. A missing picture fails the
test; an outdated one does not.

For a new theme, also add:

- `website/demo/<theme>.toml`, `<theme>.webp` (cover) and `<theme>-post.webp`: the
  blog in the pictures. Without them the pictures show Featherpost's sample blog.
  Every photo is listed there with its author, source and licence. The licence must
  allow commercial use and changes. No recognizable person, logo or brand: free photo
  licences such as Unsplash's do not cover them. The same holds for a theme's
  `screenshot.png`.
- a `.name-<theme>` rule in `website/site.css`, and the font with its licence in
  `website/fonts/`, to write the theme's name in its own font.

To see the website on your computer:

```bash
scripts/build_store.py --out /tmp/pages/themes/store/v1
scripts/build_site.py --store /tmp/pages/themes/store/v1 --out /tmp/pages/themes
python3 -m http.server --directory /tmp/pages      # http://127.0.0.1:8000/themes/
```

## Sign-off and licence

Sign off each commit with `git commit -s`. This certifies the
[Developer Certificate of Origin](https://developercertificate.org/).
Contributions are licensed under `AGPL-3.0-only`, like the repository
([LICENSE](LICENSE)); bundled fonts keep their own licence.

This project follows Featherpost's
[code of conduct](https://github.com/featherpost/featherpost/blob/main/CODE_OF_CONDUCT.md).
