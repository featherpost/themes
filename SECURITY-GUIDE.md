# Security guide

Rules for writing a theme, and the checklists for reviewing and releasing one.
To report a vulnerability, see [SECURITY.md](SECURITY.md).

## What we protect

A theme runs on other people's blogs and its author is not trusted. It must not:

- tell anyone who reads a blog, or send reader data anywhere;
- run script, or turn a blog's text into markup;
- trick readers: fake sign-in forms, redirects, hidden links;
- change after its review.

Featherpost's own limits still apply on every blog: no script runs on public
pages, templates cannot reach the network or files, and an upload is checked.
But its content policy **allows pictures from any site**, because posts may use
them. A theme with one external picture would report every reader's IP address
and pass the upload. This repository's checks exist for such gaps.

## Rules for theme authors

"Tested" rules fail the pull request. The others depend on the review.

| # | Rule | Why | Tested |
|---|---|---|---|
| 1 | Load nothing from another site: pictures, fonts, styles, `preconnect` | It reveals the reader's IP address and the page read | Yes |
| 2 | No script, `on…=`, `javascript:`, frame, `<object>` or `<embed>` | Themes run no code | Yes |
| 3 | No `<base>`, `<meta http-equiv>`, `ping` or `formaction` | They redirect or track readers | Yes |
| 4 | Two forms: the search, `GET` to `nav.search`, and the light/dark button, `POST` to `color_scheme.action`, which holds only the hidden `back` (`color_scheme.back`) and buttons named `scheme` with the value `light` or `dark`. No `form=` attribute. No password, email, phone or file field | A theme never asks for personal data | Yes |
| 5 | `\|safe` only on `post.body_html`; never turn `autoescape` off | Anything else could carry markup | Yes |
| 6 | Quote every attribute that holds `{{ … }}` | Escaping does not cover spaces | Yes |
| 7 | In `<style>` and `style=`, only `color` options or values written in the template | Escaping does not protect CSS | Partly |
| 8 | Never use a `text` option as an address | It could be a `javascript:` address | Yes |
| 9 | SVG files: no script, `foreignObject`, `DOCTYPE` or external picture | An SVG is a document | Yes |
| 10 | Pictures without metadata, files that are what their name says | GPS positions, hidden data | Yes |
| 11 | No invisible or direction-changing characters | Code that reads differently from what it does | Yes |
| 12 | Links to other sites: only a visible credit, with an honest label | Spam and phishing | Listed as `review:` |
| 13 | Do not hide, cover or rewrite what the blog says, such as the preview banner | It misleads readers and owners | No |
| 14 | Only fonts and pictures you may redistribute | Copyright | Partly |

To remove picture metadata: `exiftool -all= picture.png`.

## Checklist: author

- [ ] `scripts/test.sh <theme>` passes, and I read every `review:` line.
- [ ] I know where each new file comes from and may redistribute it.
- [ ] No name, email address, private address or key is in the files or the screenshot.
- [ ] In the browser's network panel, `fpost-theme dev` pages load only from
      `127.0.0.1` (the sample post's own videos and picture excepted).

## Checklist: reviewer

**The change itself**

- [ ] The `themes` check is green **on the last commit**.
- [ ] The pull request does not touch `scripts/`, `tests/` or `.github/`. If it
      does, a green check proves nothing, because it ran the submitted version:
      review those files first, and test the theme with the scripts of `main`.
- [ ] I read the whole diff, including CSS, SVG and `locales/`. Minified or
      encoded content that cannot be read is sent back.
- [ ] Every `data:` address is a small picture I can explain.

**What the reader sees**

- [ ] Every link to another site is visible and goes where its label says.
- [ ] Nothing is hidden off-screen, transparent or covered, apart from
      accessibility text such as "Skip to content".
- [ ] Nothing looks like a sign-in, a payment, a browser message or another
      brand.
- [ ] The preview banner is visible on `/preview/42`.

**Files**

- [ ] New pictures and fonts were opened, and their licences are right.
- [ ] A theme from a new author: the name does not imitate another theme or
      brand, and its licence allows redistribution.

Before running a submitted branch on your own computer, read its changes to
`scripts/`, `tests/` and `.github/`: `scripts/test.sh` executes them.

## Checklist: workflows and scripts

- [ ] Actions are pinned to a full commit SHA (tested).
- [ ] No `pull_request_target` or `workflow_run`; the top-level token is
      read-only (tested).
- [ ] No text from a pull request inside `${{ … }}` in a script (tested for the
      common forms).
- [ ] Only the publish job can write, and it runs nothing from the repository.
- [ ] A new `scripts/featherpost-ref` is a commit on Featherpost's `main`, and I
      read what changed in `crates/fp-theme` and `crates/fp-theme-kit`.

## The store's signing key

Blogs trust an index only when it is signed with a key built into Featherpost.
Whoever holds the private key decides what the store offers to every blog.

- The key in use is the secret `STORE_SIGNING_KEY` of the GitHub environment
  `theme-store`, limited to `main`. Its public half is `scripts/store-key.pem`.
- The maintainer keeps one copy of the private key offline (a password manager
  or a USB drive), because GitHub never shows a secret again.
- If the key is lost on GitHub, set the secret again from the offline copy.
- If the key leaks, or every copy is lost: make a new pair, replace the secret
  and `scripts/store-key.pem`, publish the store again, and release a
  Featherpost with the new public key only. The store stays closed on a blog
  until it updates; the blog and its installed themes keep working. After a
  leak, publish a security advisory: blogs that have not updated still trust
  the old key.

## Checklist: store

- [ ] The SHA-256 in `catalog/` is the one shown on the release page.
- [ ] The version was reviewed and released as below.
- [ ] Titles and descriptions are true, in `en` and `vi`.
- [ ] A change of `store.yml`, `build_store.py` or `store-key.pem` is reviewed like
      a change of the key itself.

## Checklist: release

- [ ] The tag is on the reviewed commit on `main`, and `version` was raised.
- [ ] The release workflow is green.
- [ ] The SHA-256 of a local `fpost-theme pack` equals the one in the release.
- [ ] The downloaded zip installs and previews on a test blog.
- [ ] No published tag or file is moved or replaced, ever.

## When something goes wrong

1. Confirm the report privately, in the security advisory.
2. If readers are at risk, set `yanked = true` in `catalog/` and publish the
   store, mark the release's notes as unsafe at the top and
   remove its zip. Keep the tag. This is the one case where a file is removed.
3. Fix it, raise the version, release, then publish the advisory with the
   affected versions and what owners must do: install the new version and
   activate it. Blogs do not update themselves.
4. Add a test that refuses the same problem.

## Limits of the tests

The tests read sources and the kit's sample pages. They do not see a problem
that needs other data than the samples, judge whether a page misleads, or prove
the licence of a file. A green check is where the review starts.
