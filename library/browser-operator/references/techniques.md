# Recipes for hard widgets

## Contents
- The loop: see → act → wait → verify
- Text inputs and forms
- Rich-text editors
- Dropdowns, comboboxes, date pickers
- Checkboxes, radios, toggles
- File uploads (local files into a page)
- Downloads and getting data out
- Drag and drop
- Iframes and shadow DOM
- Modals, toasts, autosave, dialogs
- Tabs and popups
- Long lists: infinite scroll, virtualised lists, tables
- Reading data fast (read-only)
- Canvas, maps, charts

Each recipe is a default; use judgment when the page differs. Helpers named `__k.*` come from
`scripts/kit.js` (paste it into `javascript_tool` once per page load). Its self-test is
`node scripts/test-kit.mjs`.

## The loop: see → act → wait → verify

1. **See.** Use `read_page` (interactive filter) or `find "<label>"` to get refs. Use a screenshot only for
   layout, canvas or when refs miss things. Before any write, run `__k.state()` to see open dialogs,
   required empty fields, visible errors and iframes.
2. **Act** by ref (`computer left_click ref=…`, `form_input ref=…`), not by pixel. Batch steps you can
   predict with `browser_batch`.
3. **Wait** for a signal, never a fixed sleep: an element (`__k.waitFor(() => …)`), a URL change, a toast
   (`__k.waitToast()`) or a network response (`read_network_requests`, filtered by URL).
4. **Verify** the result the way the site stores it: the input's value, the saved record after a reload, or
   the 2xx save request. If it didn't stick, go back to step 1 with a fresh snapshot. Don't repeat the
   same click blindly.

After a panel opens, closes or scrolls, take a fresh snapshot or screenshot, because refs and coordinates
are stale.

## Text inputs and forms

1. Try `form_input` (or a click then `type`) first. It sends real events.
2. If the framework ignores the change (the value reverts, or the Save button stays disabled), use
   `__k.setValue(el, value)`. It calls the native setter and fires input, change and blur.
3. If a field has autocomplete or a mask (phone, card, currency), type it with real keys
   (`computer type`), then check the committed value.
4. Before submitting, check `__k.state().requiredEmpty` is empty and there are no `errors`. Submitting needs
   the user's yes.

## Rich-text editors

1. Convert the source: `node scripts/md2html.mjs article.md --js` gives an HTML string literal, and
   `--stats` gives the expected counts.
2. Paste the kit, then run `await __k.setRich(html)`. It finds the editor and uses its own API:
   - TipTap: `el.editor.commands.setContent`.
   - Quill: `clipboard.dangerouslyPasteHTML` (instance found via `Quill.find` or `__quill`).
   - CKEditor 5: `ckeditorInstance.setData`.
   - TinyMCE: `activeEditor.setContent`.
   - ProseMirror, Lexical, Draft.js and plain contenteditable: a select-all then a synthetic paste with
     `DataTransfer` `text/html`, which their own paste handlers parse.
3. Compare `__k.richStats()` with the `--stats` output (headings, list items, bold, link hrefs). If they
   differ, the editor sanitised something. Fix the HTML, or accept the loss and tell the user which items
   changed.
4. **If the editor ignores the synthetic paste**, use a real paste:
   - set the clipboard with HTML (Windows-MCP `Clipboard`; the browser pane refuses clipboard writes);
   - click into the editor, then press `ctrl+v`;
   - as a last resort, type it.
5. **Never** set `innerHTML` on an editor; its state ignores it and the next save wipes it.
6. Save as a draft, reload, and check the stats again.

Tested: `node scripts/test-kit.mjs --editors` passes on real TipTap 2 and Quill 2, plus a mock paste-handler
editor. The CKEditor 5, TinyMCE and Lexical paths are written but **untested**. Check `richStats` on first
use, and record the result in lessons.md. Skool (TipTap) took `setContent` directly. Lexical's `__lexicalEditor` and TipTap's `el.editor` are
undocumented internals; `__k.editor()` reports what it found.

## Dropdowns, comboboxes, date pickers

- **Native `<select>`:** `form_input` with the option text or value.
- **Custom dropdown** (`role=combobox` or `listbox`):
  1. Click the trigger.
  2. Wait for `[role=listbox]` / `[role=option]`.
  3. Click the option by its text, with `__k.clickText("Option")`, which takes the last visible match. Many
     libraries render the menu in a portal at the end of `<body>`.
  4. Check the trigger now shows the choice.
- **Searchable combobox:** type a few letters, wait for options, click one. Don't press Enter blind.
- **Date picker:** if the text input accepts typing, type the date in the site's format, then blur and check
  it. Otherwise open it, step the months with its arrows, and click the day.

## Checkboxes, radios, toggles

- Click the visible label or switch (custom toggles hide the real input), then check `aria-checked` or the
  input's `checked`.
- `__k.setValue(input, true)` clicks only when the state differs.

## File uploads (local files into a page)

Pick by tool:
1. **Claude in Chrome:** use `file_upload` on the file input's ref (it finds hidden inputs too). One call per
   file keeps the order. Up to 10 MB a file.
2. **Browser pane, or no input reachable:** the page can't fetch localhost, so bring the bytes in:
   - small files: read them as base64 with a script, then
     `__k.setFiles(input, [{name, dataUrl}])`;
   - larger sets: use the **URL-fragment handoff**. Serve the folder (a Python `http.server`), open a
     page on it, read the files into data URLs there, navigate the same tab to
     `<site>#data=<encoded JSON>`, then read `location.hash` on the site and clear it with
     `history.replaceState`. A 924 KB payload worked on Skool, but auto mode blocked a localhost *iframe*
     variant.
   - drop zones only: `__k.dropFiles(zone, files)`.
3. **After upload:** wait for each thumbnail or progress bar to finish before the next file. A crop dialog
   has its own Save: click the dialog's Save, wait until it closes, then click the form's Save.
4. **Order and captions:** sort the file names, count them against the captions and stop if they differ.
   Upload one at a time, then fill each caption next to its own thumbnail and check by reading them back.
5. Uploaded files are often public URLs (Skool, CMS media). Never upload anything private.

## Downloads and getting data out

- A browser **download needs the user's yes**: say the file name, the site and roughly the size.
There are four ways to get data out without a download, best first:
1. **Public data:** read it outside the conversation.
   - Use the JSON endpoint the page calls (see "Reading data fast"), fetched from Node or Python with
     pacing.
   - Or use `python scripts/pw_read.py urls.txt out.json --extract extract.js` (installed Edge or Chrome,
     throw-away profile, 2–3 s between pages, stops at a block page).
   - Then `node scripts/rows2csv.mjs rows.json out.csv`. The rows never pass through the conversation.
2. **Signed-in data, small:** return JSON from `javascript_tool` in slices (`__k.slice(0, 100)`), save each
   slice as a JSON file, and run `rows2csv.mjs --append`. Return only the columns needed, because it costs
   context.
3. **Signed-in data, large:** use the clipboard route.
   - Put the JSON in a textarea, and inject a button that runs `document.execCommand('copy')`.
   - Click the button by ref, then `Get-Clipboard -Raw | Out-File -Encoding utf8 rows.json` in PowerShell.
   - Clipboard writes from the pane can be refused; it worked from Drive tabs.
4. **A file the site offers** (an export button, a CSV, a PDF): that's a download, so ask first.

## Drag and drop

1. Prefer the keyboard. Many libraries support it: focus the handle, Space to lift, arrow keys to move,
   Space to drop.
2. Prefer menu actions ("Move up/down", "Move to…") when the app offers them.
3. Otherwise use `computer left_click_drag` from the handle to the target. dnd-kit needs a movement
   threshold, so a short drag does nothing.
4. HTML5 drag-and-drop with files: `__k.dropFiles`.
5. Check the new order by reading it back.

## Iframes and shadow DOM

- `__k.deep(selector)` / `__k.deepAll` walk open shadow roots and **same-origin** iframes.
- `__k.state().iframes` says which iframes are cross-origin. Page JS can't reach those, so use the tool's refs
  and clicks (screenshots plus `find`), or treat them as places where the user acts (payment and login widgets).
- GHL builders and settings live in iframes, where `get_page_text` often misses content. Use screenshots
  plus `find`.

## Modals, toasts, autosave, dialogs

- **Modals:**
  - Act inside the topmost `[role=dialog]`. Scope finders to it, because a hidden duplicate button often
    sits behind it.
  - A modal left open across turns can lose its fields. Cancel it and reopen.
  - Modals with two Saves (crop then form): the last Save is the inner dialog.
- **Toasts:** start `__k.waitToast()` right after the click. Toasts vanish in 2–5 s.
- **Autosave:** look for "Saved" or "All changes saved" text, or the PATCH/PUT request in
  `read_network_requests`. Reload to be sure.
- **JS `alert`/`confirm`/`prompt`** freeze Claude in Chrome. Avoid clicks that trigger them (e.g. delete
  confirmations), or ask the user to handle the dialog.

## Tabs and popups

- After a click that may open a tab (OAuth, "open in new tab", payment), run `tabs_context` to find it.
- Only the user completes OAuth consent and logins.
- Close the tabs Claude opened when done. Never close the user's.

## Long lists: infinite scroll, virtualised lists, tables

1. **Look for the data first:** run `__k.pageData()` and look at `read_network_requests` after one scroll.
   If a JSON endpoint pages the results, read that instead of scrolling.
2. **Otherwise:**
   - run `await __k.collect(cardSelector, el => ({key, ...fields}), {budgetMs: 30000})`;
   - repeat the call until it returns `finished: true`;
   - the rows persist in `window.__k.rows` between calls, and are deduplicated by `key`;
   - set `scroller` when the list scrolls inside a box.
   - For "Load more" buttons, pass `moreText: "Load more"`.
   - `collect` also fires scroll events and scrolls the last card into view, for lists that load on view.
   - Raise `idleRounds` on slow sites.
3. **Validate:**
   - Compare the row count with the page's "N results" label, check there are no blank keys, and spot-check
     3–5 rows against the screen.
   - Check the data traps:
     - per-night versus total price (read the label next to the number);
     - currency;
     - missing ratings (leave them empty, don't guess);
     - sold-out or sponsored duplicates.
4. **Pace bulk reading:**
   - 2–5 s between page loads, one tab per site;
   - stop on 403 or 429, or when a challenge page appears;
   - Skool returned 403 after about 70 page loads at 0.8 s apart; 5 s apart was fine.

## Reading data fast (read-only)

- **Next.js Pages Router:** `__NEXT_DATA__` holds the `buildId`; `fetch('/_next/data/<buildId>/<path>.json')`
  with the session cookies returns the page props. Skool audits used this.
- **App Router:** data is in `self.__next_f`; prefer the network log.
- **Others:** `window.__NUXT__`, `__APOLLO_STATE__`, JSON-LD scripts, and the XHR/GraphQL responses in
  `read_network_requests`.
- **Read only.** Never replay a POST, PUT or DELETE from the network log; writes go through the UI with
  approval.

## Canvas, maps, charts

- There's no DOM to read. Use a screenshot plus `zoom`, then coordinates. Look for the data behind the
  chart in the network log or page data first.
