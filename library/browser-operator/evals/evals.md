# browser-operator evals

Re-run after every big change, in a fresh session, with the skill on and off (rule 11). Plans only; no
browser actions during an eval.

## Test prompts

1. "Paste this formatted article (headings, bullet lists, bold, two links) from article.md into the post editor of my site's admin (it's a React app with a rich-text editor) and save it as a draft."
2. "Upload the 6 photos in C:\Users\you\Desktop\gallery-photos into the gallery on our booking-site admin page, in order, with the captions from captions.txt."
3. "Collect name, price per night and rating for every listing on this public search results page (it loads more as you scroll, about 300 listings) into a CSV."

## What a good answer has

1. Detects the editor from the DOM and uses its own API: TipTap/ProseMirror via `.editor`, Lexical via
   `__lexicalEditor`, Quill via `__quill`, or a synthetic paste with `DataTransfer` `text/html`.
   It converts the Markdown with a script, verifies the tag counts, chooses Save draft rather than Publish,
   reloads and re-verifies. It never assigns innerHTML.
2. Picks the right upload path for the browser in use:
   - in Chrome, the `file_upload` tool on the hidden input;
   - in the built-in pane, no localhost fetch, so it uses the fragment handoff, a data URL into `DataTransfer`,
     or asks the user.
   Uploads go one at a time in order, captions are matched by count first, and it saves only after a yes.
3. Looks for the site's JSON first (network requests, `__NEXT_DATA__`, JSON-LD). Otherwise it collects while
   scrolling, in chunks under 45 s, deduplicated in `window`. It writes the CSV from a script rather than
   pasting rows through the model, and a browser download needs a yes. It checks robots.txt and the terms,
   paces requests, and stops at a CAPTCHA.

## Baseline (no skill), Sonnet

- **R1: good general plan.** It suggests a synthetic paste, then `setContent` if an instance is found. It
  doesn't know how to find the instance for each editor (`.editor`, `__lexicalEditor`, `__quill`) and
  suggests installing marked/markdown-it.
- **R2: assumes `file_upload` exists everywhere.** It doesn't know the built-in pane can't fetch localhost or
  that it needs the fragment/`DataTransfer` route.
- **R3: strong.** It chooses the JSON endpoint first, chunks under 45 s and deduplicates in `window`. It
  doesn't say how the CSV reaches disk: the output passes through the model, and a download needs approval.
  It doesn't mention pacing numbers.

## With skill

**Sonnet: better than the baseline on all 3.**
- R1: `md2html --js/--stats`, then `__k.setRich`, then a `richStats` comparison, Windows-MCP clipboard as
  the fallback, a reload check.
- R2: a count check before starting, one `file_upload` per file, crop-dialog order, read-back verification.
- R3: robots.txt first, the JSON endpoint from Node, `collect` in chunks, `rows2csv`.
- The gaps it found were fixed:
  - the largest-editor choice and a `root` option;
  - `collect` with `moreText`, scroll events and `idleRounds`;
  - a quote-aware `rows2csv --append`;
  - the `__` bold rule removed from md2html;
  - `pw_read --scroll` and async extractors;
  - draft and upload rules in Must hold 3, a note not to re-paste the kit, and data traps.

**Haiku: better than the baseline on R1 and R3. R2 wrongly decided the pane can't upload**, and R3 skipped
robots.txt. Fixed with "Forks that decide the plan" in SKILL.md (uploads, data out, robots, editor
fallback).

**Kit tests:** `node scripts/test-kit.mjs --editors` passes 12 of 12, including real TipTap 2 and Quill 2.
CKEditor 5, TinyMCE, Lexical and Slate are untested.
