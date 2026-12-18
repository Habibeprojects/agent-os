# Phase 1: scrape a Skool classroom you are signed in to

## Contents
1. Access rules
2. Getting a signed-in session
3. The three pane scripts
4. Data shape
5. Fallbacks and other platforms

## 1. Access rules

- Only what the user's own account can already open. Locked courses (`lock` 1 = paid tier, 2 = restricted) are recorded in
  `locked.json` and reported, never fetched, never worked around.
- Never type a password, create an account or join a group for the user. Logging in and joining are theirs to do.
- Do not add proxies or rotate sessions. Slow and resumable is the design (0.6 s between requests, back-off on 403/429).

## 2. Getting a signed-in session

A Skool exporter script (`skool_course_export.py`, if you have one) needs a `cookies.json`, and that file is usually `{}`: Skool's
auth cookie is not readable from page JavaScript, so you cannot extract it from the pane. Do not fight this. Use the pane itself:

1. Open the classroom in the built-in Browser pane (`navigate` to `https://www.skool.com/<community>/classroom`). The community
   slug is the URL segment after `skool.com/` (for `skool.com/<community>/classroom` it is `<community>`).
2. If the page redirects to `/about` and shows a LOG IN button, the pane is not signed in. Tell the user, in one message:
   open the Browser pane (it may be hidden), log in there, say "done". A login in their normal Chrome does not carry over,
   because the pane keeps its own session. Bring the login page up for them (`/login`) and wait.
3. If the Claude-in-Chrome extension is connected (`list_connected_browsers` is non-empty) it can be used instead; check that first,
   it is quicker when the user's Chrome is already signed in.
4. Re-navigate to the classroom and confirm: the tab title becomes "Classroom · <Community>" and `1_list_courses.js` returns courses.

## 3. The three pane scripts (`scripts/pane/`)

Run each with the pane's `javascript_tool` (paste the file's contents; `top-level await` works).

1. `1_list_courses.js`: lists courses with lock state. Report the open/locked split to the user before scraping.
2. `2_scrape_lessons.js`: set `COMMUNITY`, run. It walks every course tree, then fetches each open lesson page in the background
   (0.6 s apart, retries 2/5/12 s). About 2 minutes for 91 lessons. Poll `window.__prog` with a short `javascript_tool` call every
   ~30-60 s (`{done,total,fail,finished}`); do not wait in a foreground loop. The pane throttles when hidden, so the same 91 lessons
   took ~2 min the first time and ~6 min the second. If `fail` is non-empty (a lesson that stayed 403/5xx through the back-off),
   wait a minute and re-run the script: it is idempotent, and `3_copy_payload.js` reports the failures. A failed lesson is ABSENT from
   the payload, so compare the payload's lesson count with the open-lesson count from step 1 before moving on.
3. `3_copy_payload.js`: adds a COPY PAYLOAD button. Find it (`find "COPY PAYLOAD"`), click it by ref, then on the host:
   `PowerShell: Get-Clipboard -Raw` and write the text UTF-8 without BOM to `<project>/_payload.json`
   (`[IO.File]::WriteAllText($p, $t, (New-Object Text.UTF8Encoding($false)))`).
   Why a button: Skool's CSP blocks fetch to a localhost receiver and `navigator.clipboard.writeText` is denied, but
   `execCommand('copy')` from a real click works. The harness warns that the page wrote to the clipboard: expected.

Then `prep_lessons.py --project DIR` builds `lessons.json` and `locked.json` and prints hosts, hours and locked courses.

## 4. Data shape

- `__NEXT_DATA__.props.pageProps.allCourses[]`: `{id, name, metadata:{title, privacy, numModules}}`; `name` is the URL slug.
- Course page `pageProps.course`: `{course, children:[...]}`, a tree; leaves are lessons with `metadata`.
- Lesson `metadata`: `desc` (`"[v2]"` + JSON document tree; `render_skool_desc` turns it into text), `videoLink`, `videoLenMs`,
  `resources` (a JSON-encoded STRING, not a list), `videoStream`/`videoThumbnail` (signed Mux data; the scrape drops them),
  `hasAccess`.
- The course-level payload carries a real `desc` for about one lesson; the per-lesson `?md=<id>` page has the body. That is why the
  scrape is one request per lesson.
- Written bodies are usually only the YouTube description (promo links, guest bios, sometimes chapter timestamps). The content is
  in the videos, so do not judge a course by its text bodies.

## 5. Fallbacks and other platforms

- With a user-supplied cookie export (Cookie-Editor JSON, never pasted in chat),
  `skool_course_export.py --cookies-json cookies.json --community <slug>
  --output DIR --transcripts` does the same job offline and can also download attachments, images, videos and Loom transcripts.
  Its output is a different layout (`_lessons.json`, one HTML page per lesson): convert the
  lessons into `_payload.json` shape, or feed its `course-builder/` markdown bundle to course-script-builder instead.
- Other platforms (Teachable, Kajabi, Circle, Thinkific...): same idea, read the data the page already embeds while the user is
  signed in; inspect the page's JSON first. Keep the output in the same `_payload.json` shape and the rest of the pipeline works.
