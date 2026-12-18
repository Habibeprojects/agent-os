---
name: brand-artifacts
description: Builds visual deliverables (one-pagers, carousels, proposals, reports, slides, social graphics) as HTML first from a brand book, exports to PDF/PNG last, and files every result in one artifacts inbox with an index. Use when the owner asks for a visual, a deck, a carousel, a one-pager, a brochure, a proposal design, or "make it on-brand", for his own brands or a client's.
---
# brand-artifacts
**Never invent client facts** (prices, reviews, licences, results). **No internal paths or tool names** in client files. Export is the last step.

## Steps
1. Pick the brand: the owner's → `brand/own/brand-book.html`; a client → `brand/<client>/brand-book.html`. No book yet → make one first (step 1b) and get his OK.
   - 1b. From a site/screenshot/deck he likes: extract colours, fonts, spacing, components into `brand/<name>/brand-book.html` (copy the structure of an existing brand book).
2. Plan the piece in ≤ 6 lines: reader · goal · format/size · sections · the one number or message that must land.
3. Build one self-contained HTML file in `artifacts/YYYY-MM-DD-<slug>/index.html`. Use only brand-book colours and fonts.
4. **Check against the banned defaults** (fail any → fix, go back to 4):
   - cream/off-white page backgrounds · italic accent words in headlines · "01 / 02 / 03" section labels · monospace labels · pill buttons everywhere · emoji bullets · fake logos or testimonials
   - text readable at target size; RTL correct for Arabic; nothing cut off.
5. Render and look at it (screenshot via the browser or `python -m http.server`). Fix what looks wrong.
6. Export last: PDF via browser print / PNG via screenshot, into the same folder.
7. Add a row to `artifacts/INDEX.md`: `date · slug · client/brand · format · status (draft/sent) · note`.

## Formats (strong defaults)
| Piece | Size |
|---|---|
| Carousel slide | 1080×1350 |
| Story / reel cover | 1080×1920 |
| One-pager / proposal | A4 portrait |
| Slides | 1920×1080 |
More rules: `references/design-playbook.md`.
