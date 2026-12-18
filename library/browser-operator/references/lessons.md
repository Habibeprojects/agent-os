# Lessons from real sessions (what broke, what fixed it)

## Contents
- Seeing the page
- Logins and sessions
- Getting data in and out
- Clicks, forms and scripts
- Headless Chrome and Playwright here
- Blocked sites and dead ends

Collected from many past browser sessions. Add a line when something new breaks.

## Seeing the page

| Symptom | Fix |
|---|---|
| Pane screenshot "timed out… not displayed", or black or cropped | The pane is hidden and composites no frames. Ask the user to show it, or verify through the DOM (`get_page_text`, `read_page`, rects and computed style through `javascript_tool`) and say "verified via DOM, not visually" |
| Hidden pane: timers throttled, animations frozen, autoplay paused (`visibilityState === "hidden"`) | Check the behaviour in real headless Chrome (`scripts/test-kit.mjs` pattern, or web-atelier `shot.mjs`). Set `transition='none'` before measuring |
| Programmatic scroll fires no `scroll` events in the pane | Dispatch `new Event('scroll')` yourself when testing scroll logic |
| Claude in Chrome screenshots freeze or go stale | Chrome stops rendering in the background. Ask the user to bring the window to the front |
| Clicks or screenshots fail: "not on screen" | Run `tabs_select` first, `scroll_to` the ref, and `resize_window` (e.g. 1280x900) to force a repaint. Reset to `desktop` after |
| A narrow pane breaks position-based finders | Resize first; find by role or text, not by x position |
| Pane viewport emulated at 1600×1000: screenshots come back at 800×500 and `scroll` fails with "page, zoom or size has changed" | Click in the screenshot's own frame. Take a new screenshot before `scroll`, or scroll with JS (`element.scrollTop`, `scrollIntoView`) |
| A click on a menu item misses after the menu opened (the `find` ref was read before it) | A ref or coordinate is good only for the screen it was read from. After a menu opens or the layout shifts, `find` again or take a new screenshot, then click the item you just read |
| The pane refuses a Google Docs or Sheets URL | Read the file with its connector (Google Sheets, Docs, Drive) instead of the page |
| The pane hangs at `readyState: "loading"` on a dev server | Try `http://127.0.0.1:<port>` instead of `localhost` (or the reverse). Check against a production build |
| The pane shows an old version | Add `?v=N`. `file://` is refused, so serve with `python -m http.server` or `.claude/launch.json` |

## Logins and sessions

| Symptom | Fix |
|---|---|
| Logged in to Edge or Chrome, but not in the pane | Logins don't carry over. Use Claude in Chrome (`list_connected_browsers`) when the user's Chrome is signed in, or the user signs in inside the pane. Claude never types passwords |
| The auth cookie can't be read from JS (httpOnly) | Work from inside the signed-in tab: `fetch` same-origin with the session, about 0.6 s apart, retrying at 2, 5 and 12 s |
| The first write in a connected app is refused ("Unrequested Commit in a Connected App") | Stop and ask the user for a scoped yes (e.g. "create everything as drafts"). Never route around it with another technique |

## Getting data in and out

| Symptom | Fix |
|---|---|
| A page can't `fetch('http://127.0.0.1:…')` ("Failed to fetch", local network protection, CSP) | Use the URL-fragment handoff (techniques.md, File uploads), or a data URL plus `__k.setFiles` |
| A localhost iframe or relay into a Google tab is blocked ("Expose Local Services") | Don't retry variants. Use Claude in Chrome `file_upload`, or ask the user |
| `navigator.clipboard.writeText` is denied | **Clipboard out**: inject a button whose click handler copies a textarea with `document.execCommand('copy')`, click it by ref (it needs a real click), then read it with PowerShell `Get-Clipboard -Raw` into a UTF-8 file |
| Collected data held only in page memory was lost when the pane closed | Export in batches (`__k.slice`) as you go |
| Saving people's data was refused ("PII data handling") | Collect only what the task needs, and ask before storing personal data |
| The pane can't open new tabs for some actions (Drive "Save as Google Slides") | Do it in Claude in Chrome, or ask the user |
| Uploading local files to Drive | Only Claude in Chrome `file_upload` worked |

## Clicks, forms and scripts

| Symptom | Fix |
|---|---|
| React ignores a typed value | Use `__k.setValue` (native setter plus input, change and blur events) |
| Some buttons ignore JS `.click()` (Skool "New course", the page pencil, Flow's submit arrow) | Use a real click by ref (`find`, then `scroll_to`, then `left_click`) |
| `javascript_tool` stops at about 45 s | Keep calls under 30 s. Start long jobs async, store progress in `window.__prog`, and poll with short calls |
| Re-running code throws "Identifier has already been declared" | The page context persists. Wrap code in an IIFE, or use `window.x =` / `var` |
| A script dies silently because of a variable named `top`, `name`, `status` or `parent` | Those are browser globals. Rename them |
| A full navigation inside a script loses the result | Navigate in a separate call, then re-paste the kit |
| A leaf-text finder hits the wrong or hidden element (`TypeError … reading 'click'`) | Use the last visible match, scope to the dialog or form, or exclude `<a>` (`__k.clickText` does this) |
| A field that was too long failed silently (Skool titles over 50) | Check length limits before saving, and reload to confirm |
| Typing started before a dialog finished opening | Wait for the field, check it after typing, and re-fill it if empty |
| A side panel covered the control | Close side panels before clicking page controls |
| GHL builders: `get_page_text` misses content, and deep links render blank | They're in iframes. Use screenshots plus `find`; navigate through the sidebar |

## Headless Chrome and Playwright here

| Symptom | Fix |
|---|---|
| `npx playwright test` fails: chromium-headless-shell missing | No Playwright browsers are downloaded. Use `channel: 'msedge'` / `'chrome'` (as `scripts/pw_read.py` does), or ask before `npx playwright install chromium` |
| Node in the Bash sandbox can't see `chrome.exe` | Run from the PowerShell tool with `$env:CHROME_PATH` set |
| A screenshot of the new-tab page still says "saved" | Another Chrome holds the default profile. Use a throw-away `--user-data-dir`, and delete the old output first |
| A Git Bash path `/x` becomes `C:/Program Files/Git/x` | Use `MSYS_NO_PATHCONV=1`, or drop the leading slash |
| `claude mcp add … -- cmd /c npx …` saved as `cmd C:/ npx` | Same Git Bash rewrite. Prefix the command with `MSYS_NO_PATHCONV=1`, then check it with `claude mcp get <name>` |
| Port 4195 refused | Windows reserves 4193–4292 (Hyper-V). Pick another port |
| Flaky runs | The live Google Analytics tag was loading. Block or stub analytics in tests |
| `page.setContent` over a live Next.js page gave "Application error" | Go to `about:blank` first |
| Parallel agents fighting over one browser | Give browser work to one agent at a time |

## Blocked sites and dead ends

- **CAPTCHA, Cloudflare "Just a moment…", 403 (Indeed, Seek, Glassdoor, NCBI, Google reviews):** stop and say
  what was blocked. Prefer an official API or a public dataset. Never bypass.
- **Search engines CAPTCHA-block the user's IP (common from Morocco).** Use the search tools, not browser Google searches.
- **Reddit** is blocked in WebFetch and in the pane. **WhatsApp catalog links** (`wa.me/p/…`) can't be read,
  so ask for screenshots.
- **A plain-HTTP iframe on an HTTPS page** renders as `about:blank` (mixed content). That's the cause, not
  the widget.
