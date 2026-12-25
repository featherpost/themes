# Theme guide

What a theme in this repository must be, and the conventions that keep the
themes alike under the surface: a blog owner who switches theme finds the same
settings, and a maintainer finds the same names.

What a theme *can* contain is Featherpost's
[theme contract](https://github.com/featherpost/featherpost/blob/main/docs/themes.md);
the security rules are in [SECURITY-GUIDE.md](SECURITY-GUIDE.md); branches, versions
and releases are in [CONTRIBUTING.md](CONTRIBUTING.md). This guide does not repeat
them.

**Must** is a condition for merging. **Should** may be broken for a reason given
in the pull request. **[T]** marks what `scripts/check_conventions.py` tests; the
rest depends on the review.

## 1. What makes a theme

1. It **must** serve one kind of blog, said in one sentence: "for food and drink
   blogs", not "modern and clean".
2. It **must** differ from the other themes in layout or in how it presents
   posts. Other colours alone are a new `palette` choice in an existing theme.
3. Its idea **must** come from the blog's subject and carry through the pages.
   Bếp: new posts are order tickets, older ones a menu, tags plates.
4. It **must** be complete: every page, both languages, light and dark, phone to
   desktop. There are no half-finished or "beta" themes.
5. It **must** fit any blog of its kind. No invented content, slogan, address or
   opening hours: what readers see is the owner's text or a label.
6. No advertising, paid version, sign-up or request for a donation. One credit
   line in the footer is allowed.
7. Someone **must** agree to look after it: fix defects and follow new versions
   of the contract.

**Name.** `name` is one to three plain words in lowercase ASCII, joined by `-`
(Vietnamese without accents: `bep`, `phuot`). It says the subject. No brand or
person's name, nothing that sounds official (`featherpost-…`), no `theme`,
version or colour in it. It never changes. The title that people read, with
accents, is in `catalog/`.

**Origin.** A theme made from another one, or from the starter, keeps its licence
(`AGPL-3.0-only`) and names it in the README. Do not copy the look of a
commercial theme or of a brand.

## 2. Blogs are not like the sample

The preview shows a full blog with good pictures. Each of these **must** also
look intended:

- no logo, no cover, no description, no post, one post, no tag;
- a post without cover, summary or tags; a small or portrait cover;
- a blog name or title of 60 characters or more, and a long word without spaces;
- 1 tag and 200 tags; a post with 40 headings;
- a preview (its banner visible), an HTML post, and About as text, HTML or PDF.

An empty part is left out with its heading; never show an empty box. Text is
wrapped, not cut: `…` only where the full text is one click away.

## 3. Templates

- Start from the theme nearest to yours. Partials that do not carry the theme's
  idea (`_meta`, `_nav_links`, `_neighbours`, `_paging`, `_scheme_button`,
  `_search_form`, `_summary`, `_tags`, `_title`, `_toc`, `_cover`) **should** stay the same as in
  the other themes, so a fix can be carried over. A fix in one of them **should**
  reach every theme that has it.
- Partials are named `_lowercase_words.html`. **[T]** One partial, one purpose.
  The theme's own parts are named after its idea: `_ticket`, `_stop`.
- `about.html` **must** exist, although the contract makes it optional. **[T]**
- `base.html` **must** have `<html lang="{{ site.language }}">`, a first link to
  `#main`, `<main id="main">`, the feed link, and About in the menu when
  `nav.about` is set. **[T]** (partly)
- `body` classes say the state of the page or an option (`no-toc`, `no-trail`),
  not a look (`big-blue`).
- Comment what is not obvious, above all why a value is safe where it is printed.

## 4. Options

Owners keep their habits between themes, so these keys always mean the same:

| Key | Type | Meaning |
|---|---|---|
| `palette` | `select` | Colour set. The last choice is `custom` |
| `main` | `color` | Main colour, used when `palette` is `custom` |
| `accent` | `color` | Accent colour, used when `palette` is `custom` |
| `show_toc` | `boolean` | Table of contents on posts |

- A shared key **must** have this type, and a `palette` with `custom` comes with
  `main` and `accent`. **[T]**
- `templates/base.html` writes a set's two colours as `'key': ['#main', '#accent']`,
  as in `bep`: [the website](CONTRIBUTING.md#the-website) reads them there.
- At most 10 options. **[T]** Offer a choice only if owners would really differ;
  otherwise decide for them.
- The defaults **must** be the theme at its best. The screenshot shows them.
- A boolean is named for what "on" does: `show_trail`, `tilt_photos`; never
  `hide_…`, `no_…` or `disable_…`. **[T]**
- A label says what the owner sees change, in both languages, without words such
  as "CSS" or "sidebar". An option that depends on another says so.
- Do not repeat Featherpost's own settings: logo, cover, fonts, text size,
  language.
- Removing or renaming a key or a choice loses the owner's setting: it is a major
  version.

## 5. Text

- Keys are `area.name` in lowercase with `_`. **[T]** Areas: `nav`, `home`, `post`,
  `page`, `tag`, `tags`, `search`, `about`, `error`, `preview`, `footer`, `a11y`.
  Use the existing key when another theme already has the text.
- The theme's voice belongs in a few headings ("Fresh from the kitchen").
  Buttons, menu, errors and the search say plainly what they do.
- Write the Vietnamese as Vietnamese, not as a translation. No exclamation marks,
  no emoji, no capitals for emphasis (use CSS for a stylistic uppercase, and check
  it with Vietnamese accents).
- `{n}` needs a wording that is right for 1, or a separate key (`tag.posts_one`).

## 6. Style

- One `assets/style.css`, in this order: fonts, colours, base, header and menu,
  the theme's own parts, tags, search, post, footer, small screens. A comment
  starts each part.
- **Colours** are variables on `:root`. `base.html` sets `--main` and `--accent`
  from the palette, and every other colour is derived from these two with
  `oklch(from …)`, its lightness clamped, so that any pick stays readable. Before
  that, give fixed colours for browsers without it.
- **Dark mode must** exist, with `color-scheme` and `light-dark()`. **[T]** It
  follows the reader's device until the reader presses the light/dark button at
  the end of the menu (`_scheme_button.html`). Featherpost keeps the choice and
  gives it back as `color_scheme.current`; `base.html` puts it on `<html>` as a
  class. Older servers do not have the variable: test `color_scheme is defined`.
- **Fonts.** Post titles use `--font-heading` and post text `--font-body`, with a
  fallback; post text is sized by `--font-scale`. **[T]** The theme's own font is
  for the interface and the blog's name. At most two families, WOFF2, split into
  `latin`, `latin-ext` and `vietnamese` with `unicode-range`, `font-display: swap`.
  It **must** have every Vietnamese letter: try "Phở Đặc Biệt Ưỡn Ẹo Kỹ Thuật".
- **Post text** is 17 px or more, about 60 to 75 characters a line, line height
  1.6 or more. Every block of `/posts/kitchen-sink` is styled on purpose.
- Sizes in `px` or `rem` for the interface, `em` inside post text. Prefer `clamp()`,
  grid and flex to many breakpoints. Class names are short, lowercase, and say what
  the thing is. Avoid `!important` and selectors by `id`.
- **Motion** is rare, short, and inside
  `@media (prefers-reduced-motion: no-preference)`. **[T]** Nothing moves by itself.

## 7. Accessibility

- Text has a contrast of 4.5 : 1, large text and icons 3 : 1, in every palette,
  light and dark. Text over a photo has a solid or darkened ground of its own.
  Colours that a writer gave to words in a post are the writer's.
- Everything works with the keyboard, in the order it is read, with a visible
  `:focus-visible` style. **[T]** Never remove the outline without another. **[T]**
- Menu, buttons and fields are at least 44 px high. Other links have at least
  24 px to themselves.
- One `h1` a page; levels are not skipped. Lists of posts use `h2` or `h3`.
- A decorative picture has `alt=""`; a post's cover uses `cover.alt`. An icon alone
  has a name (`aria-label`), and the current menu item `aria-current="page"`.
- Nothing scrolls sideways from 320 px up; wide tables and code scroll in their
  own box. The page works at 200 % zoom.

## 8. Weight

Blogs run on small servers and are read on phones. **[T]**

| | At most |
|---|---|
| All `.css` | 40 KiB |
| All fonts | 300 KiB |
| Other pictures, without the screenshot | 200 KiB |
| `assets/screenshot.png` | 1.5 MiB |

Pictures print `width` and `height`, so the page does not jump. Pictures below the
first screen have `loading="lazy"`; only one has `fetchpriority="high"`.

## 9. Files, screenshot, README

- Asset names are lowercase ASCII with `-`. **[T]** `icon.svg` is square and readable
  at 16 px. **[T]** (that it exists)
- The **screenshot** is the front page at 1280 × 800 with default options, light, in
  Vietnamese, with believable sample content. No browser frame, no text about the
  theme, no real person's data, and only pictures you may redistribute.
- The **README** is for blog owners, in Vietnamese first, about one screen:

```markdown
# Tên theme

Một câu tiếng Việt: dành cho blog nào, điểm riêng là gì.

The same sentence in English.

## Tuỳ chọn

- **Tên tuỳ chọn như trong admin**: có tác dụng gì.

Ảnh bìa, logo và font chữ đặt ở Blog trong trang quản trị.

## Giấy phép

AGPL-3.0-only (xem `LICENSE`). Font và ảnh đi kèm: tên, giấy phép.
```

The headings `## Tuỳ chọn` and `## Giấy phép` are required. **[T]**

## 10. The life of a theme

1. **Propose** in an issue: who it is for, its idea in one sentence, a sketch of the
   front page and of a post, the fonts. Agree before you build.
2. **Build** with `version = "1.0.0"`, and check it against this guide.
3. **Review**: a maintainer looks at every page, as in the checklist below.
4. **Release and list** as in [CONTRIBUTING.md](CONTRIBUTING.md#releases).
5. **Maintain**: a defect that hides or breaks content comes first. A redesign that
   owners would not recognise is a new theme, not a new version.
6. **Retire** a theme nobody looks after: withdraw its versions from the store with
   `yanked`, and say so in its README. Its folder, tags and releases stay, because
   blogs still use them.

## Checklist: a new theme

- [ ] The issue was agreed, and the theme is what it says.
- [ ] `scripts/test.sh <theme>` passes.
- [ ] Every page at 320, 768 and 1280 px, light and dark, `en` and `vi`.
- [ ] Every palette, and `custom` with white, black and bright yellow.
- [ ] The cases of [section 2](#2-blogs-are-not-like-the-sample), at least no logo,
      no cover and a long name.
- [ ] The whole site with the keyboard only, and at 200 % zoom.
- [ ] A real blog with the owner's fonts set in Blog › Fonts, large text included.
- [ ] README, screenshot and `catalog/` text say the same, in both languages.
- [ ] The author checklist in [SECURITY-GUIDE.md](SECURITY-GUIDE.md#checklist-author).
