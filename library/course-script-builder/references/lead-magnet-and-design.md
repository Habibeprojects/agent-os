# Lead magnets, guides and the design system

Mode 6 and every HTML/PDF build. A lead magnet is a genuinely useful standalone resource with one quick win, built from the user's own material, styled so a clinical audience takes it seriously. `scripts/build_doc.py` turns markdown into self-contained HTML with print CSS and, with `--pdf`, a PDF through headless Edge or Chrome. No pip installs.

## Contents

1. Supported outputs
2. What every lead magnet contains
3. The style catalogue
4. The default: Gumroad-inspired editorial
5. Build commands
6. Markdown the builder understands
7. Print rules: A4, US Letter, page breaks
8. Designing the document, not just styling it
9. Verifying the build (Gate 7)

## 1. Supported outputs

Self-contained HTML; print-ready PDF; workbook; checklist; quick-start guide; clinical reference guide; assessment; scorecard; case-study report; implementation roadmap; mini-course outline. All are markdown files built with the same script; the template in `templates/lead-magnet.md` is the starting shape, and `output-templates.md` has the section patterns for each type.

## 2. What every lead magnet contains

In this order unless the type demands otherwise:

1. Clear promise (title as the reader would say the outcome)
2. Intended audience, and who it is not for
3. Immediate quick win (usable in the first screen, before any preamble)
4. Original framework (the user's, named by the user)
5. Practical checklist or worksheet
6. Example (the user's own, de-identified, or a labelled hypothetical; never a fabricated patient story)
7. Action plan
8. Ethical disclaimer block for the audience (`clinical-quality-and-safety.md` §7, `ai-privacy-and-ethics.md` §6)
9. References (primary sources; review date)
10. Next-step call to action (one, stated plainly)

No fake testimonials, no fabricated outcomes, no exaggerated medical or financial promises.

## 3. The style catalogue

`build_doc.py --list-themes` prints what is installed. Offer the choice once, default to gumroad, then keep the pick for the session.

| Theme | Look | Use it for |
|---|---|---|
| `gumroad` **(default)** | Gumroad-inspired editorial: cream page, black hairline borders, hard offset shadows, bold hierarchy, pink accent | paid products, workbooks, lead magnets that should feel like a thing you bought |
| `clinical` | clinical minimal: white, navy accent, thin rules, generous whitespace, tabular | clinical reference guides, checklists, monitoring sheets |
| `consulting` | premium consulting: charcoal and gold, wide margins, numbered sections, restrained | positioning documents, advisory proposals, high-ticket offer material |
| `academic` | academic journal: serif body, two-tone headings, numbered references, footnote feel | evidence summaries, integrative-intervention worksheets |
| `editorial` | modern editorial: serif magazine, drop cap, centred pull-quotes | long-form guides, manifestos |
| `wellness` | warm wellness: sand and sage, soft rounded cards, calm | patient-education outlines, reflection worksheets |
| `luxury-medical` | luxury medical brand: deep green, ivory, thin gold rules, small caps | premium private-practice brand material |
| `notion` | neutral, quiet, document-like | SOPs, internal guides |
| `dark-pro` | dark UI, green accent | screen-read HTML; not for print |
| `minimal` | nearly unstyled | printable worksheets to write on |
| `brand-bold` | huge type, coloured cover block | free lead magnets that must survive a 20-second skim |
| `teleprompter` | dark, very large type, auto-scroll HUD | the on-screen reader for recording, not a deliverable |

**User-provided brand system**: pass `--css <file>` with their stylesheet (loaded after the theme, so it overrides), `--accent`, `--font`, `--logo`, `--footer`. If they have a full brand system, copy its variables into a new `assets/themes/<brand>.css` following `_base.css` variable names and it becomes selectable.

## 4. The default: Gumroad-inspired editorial

Inspired by, never a copy of: no Gumroad logo, wordmark, product imagery or protected assets. The characteristics implemented in `assets/themes/gumroad.css` are bold editorial hierarchy; high contrast; clear cards and callout boxes with strong borders; spacious layouts; modern typography; scannable tables and checklists; accessible contrast and readable sizes; strong print layout with clean page breaks; responsive HTML; no external dependencies.

## 5. Build commands

```bash
# lead magnet, default theme, PDF, A4
python build_doc.py build/lead-magnet/guide.md --theme gumroad --pdf \
  --title "The 10-Minute Interaction Check" \
  --subtitle "A clinician's checklist before adding any supplement to a medication plan" \
  --eyebrow "Free clinical guide" --author "Dr Name" --date "2026-09" --toc

# US Letter, brand system, logo
python build_doc.py build/lead-magnet/guide.md --theme clinical --pdf --page-size letter \
  --css brand/brand.css --logo brand/logo.png --footer "practice.example · general information, not medical advice"

# stitch a workbook from several files, page-broken between them
python build_doc.py build/assets/workbook-00.md --extra build/assets/workbook-0*.md \
  --theme gumroad --pdf --toc

# teleprompter page for recording, plus a speakable text export with runtime
python build_doc.py build/script/M1.L1.md --theme teleprompter --txt --speakable --wpm 140
```

Interpreter, browser and per-machine notes are in SKILL.md, "Needs".

| Flag | Effect |
|---|---|
| `--pdf` | render a PDF next to the HTML; HTML is always written |
| `--page-size a4|letter` | `@page` size (default a4); the CSS is compatible with both |
| `--css <file>` | extra stylesheet inlined after the theme (brand system) |
| `--toc` | contents from H2/H3 |
| `--accent` / `--accent-soft` / `--font` | overrides without editing CSS |
| `--eyebrow` / `--title` / `--subtitle` / `--author` / `--date` / `--logo` / `--footer` | cover and footer |
| `--extra` | append more markdown files, page-broken |
| `--no-cover-break` | keep cover and content on one page |
| `--txt --speakable --wpm` | plain-text export of what is spoken, with runtime |
| `--browser` | explicit Chrome/Edge path |

## 6. Markdown the builder understands

Headings, bold/italic/strike, code and fenced code, links, images, ordered/unordered/nested lists, task lists (`- [ ]`), tables with alignment, blockquotes, rules, raw HTML passthrough. Extras: callouts `> [!NOTE]`, `[!TIP]`, `[!WARNING]`, `[!IMPORTANT]`, `[!ACTION]`, `[!EXAMPLE]`; page break as a line containing only `+++`; highlight `==text==`.

Use `> [!WARNING]` for the disclaimer block so it is visually distinct and survives print.

## 7. Print rules: A4, US Letter, page breaks

- The base CSS sets `@page` margins and `break-inside: avoid` on callouts, tables rows, code and images; headings avoid a break after them.
- Choose `--page-size` per audience (US → letter). The layout is fluid, so both work from one source.
- Put `+++` before each major section that should start a page (the worksheet, the references), and never inside a table.
- Keep tables under six columns for print; split wider ones.
- Checkboxes render as real boxes; leave room after each worksheet prompt (a blank table cell) for handwriting.
- Dark themes are screen-only; do not ship them as the printable version.

## 8. Designing the document, not just styling it

1. A cover that states a promise, not a topic.
2. Value in the first screen: "the short version" before any preamble.
3. One idea per page-ish block; use `+++` to control landings.
4. Tables and checklists over paragraphs.
5. Three or four callouts in the whole document.
6. A worksheet the reader fills in gets kept; one they only read gets closed.
7. One CTA, stated plainly, at the end.
8. Disclaimer and references present and visible, not buried in grey 8-point.

## 9. Verifying the build (Gate 7)

The script prints JSON with `html`, `pdf`, `pdf_pages`, `pdf_bytes`. `pdf` must not be null and the page count must be plausible. Open page one and the worksheet page; rendering fails quietly (overflowing table, broken image, a callout split across pages). Check the disclaimer and references are present, the CTA is one and relevant, and `claim_check.py --audience <clinician|patient|general>` is clean. If `pdf_error` mentions no browser, pass `--browser` with the Edge path.
