# Google Flow in the browser (flow.google.com)

## Contents
- Setup and spending gate
- Generating (chat agent)
- References and first frames
- Checking a clip, saving a frame
- Downloading
- When the page freezes
- Uploading a local file
- Image batches (10+ stills in one project)
- Driving the desktop with Windows-MCP

Measured 2026-10-09/10 on the user's Pro plan in Edge (Claude in Chrome, "Browser 1"). Flow changes often: when a
control isn't where this says, find it with `find`/`read_page` and update this file.

## Setup and spending gate
- The user signs in themselves; never type a password. Work in the project the user names, or create one per film.
- Settings (sliders icon in the chat box) → **Agent settings**: keep **Confirm before generating = Always** (the
  spending gate); image default: aspect, ×1-×4, model (Nano Banana 2.1); video default: 16:9 or 9:16 only (no 1:1),
  ×1-×4, model (Omni 1.1 Flash, Veo 3.1 Lite/Fast/Quality). Use ×1 for video, ×2 for image sheets.
- The user (2026-10-22): spend credits freely, no need to ask per batch; still approve each card and report the total.
- **Characters** (measured 2026-10-22): top-bar **+** → Create character → **Add from project** → pick the model
  sheet → name it (pencil) and fill "Character info" (the Flow agent reads it) → **Done**. Wait ~3 s after adding the
  image before typing, or the name and info are lost. In the chat's asset picker a **Characters** tab lists them; attach
  them like images. A set image with all characters in it (Nano Banana, characters + a scene attached) then works as
  the shared reference: 7 different shots asked in ONE message came back as 7 separate on-model images.
- The asset picker searches **titles** only (Flow names each image itself, e.g. "Fenn and Tiko in studio"), not the
  prompt text: clear the search and step with the arrow keys, reading the preview.
- The picker opens higher once the chat box holds attachments: take a screenshot before clicking its tabs.
- 2026-10-22: the "unusual activity" refusal came on the FIRST video prompt after ~15 image prompts and many picker
  clicks in ~40 minutes. Images do not seem to trigger it; pace before a video prompt. It then refused every video
  prompt sent through the extension (3 of 3, even after a 10-minute pause and a fresh page load) while image prompts
  still worked. Do not keep retrying: write the clip prompts into a file (image name to attach + prompt) for the user
  to paste, and take over again at the download.
- **Tools** (left nav → Tools → Create New, measured 2026-10-22): describe a tool in plain words and Flow's Tool
  Builder writes a small app (Preview + Code tabs; building costs no credits, running it may). the user's batch tool
  "Shot List to Clips" (pinned in the left nav) takes pasted rows `ID | image title | 4/6/8/10 | action`, shows credits
  (98 for video 2), and runs every row with one Generate All. Its image auto-match failed; each row's **Find in
  Project** opens Flow's real picker (search the title, Add media). The builder ALSO saved its own placeholder
  character sheets into the project (a purple TV-headed "Vela" with text): point the character chips at the real
  model sheets, and never use those images. The app runs in a cross-origin iframe: drive it by screenshots only.
- Meta AI (meta.ai, tried 22 Oct at the user's request): "Video generation isn't available to you right now" on
  the user's account; it only offered stills, a storyboard or a flip-book GIF.
- Measured credits: Omni 1.1 Flash 4 s = 7, 6 s = 10 (again 2026-10-22). Failed generations are refunded. Other prices: read them on
  the confirm card before approving and tell the user the running total.
- 2026-10-17: the chat agent ignored "4 s / 6 s" in a 4-clip request and made 8 s Omni Flash clips; the confirm card
  said 48 credits (12 each) even after asking again with exact durations, while its post-approval breakdown claimed
  7/10/7/7 = 31. Trust the confirm card, quote that number to the user, and plan to trim 8 s clips (`c0`/`t1`).

## Generating (chat agent)
1. Type the prompt in the chat box. Multi-line prompts: Enter may only add a line; click the send arrow.
2. The agent answers with a plan and a confirm card ("costing N credits"): click **Approve**. Never click
   "Always approve" (it removes the gate for the rest of the project).
3. "Scheduled / queued" is normal; check the grid after ~30-60 s (left nav **Videos** filters to videos).
4. A failed tile says "Failed ... refunded": retry once with simpler wording ("presses" instead of "slams").

## References and first frames
- **+** in the chat box opens the asset picker. Hover does not change the preview: move the highlight with the
  **Down/Up arrow keys**, read the preview on the right, then click **Add to prompt**. Clicking a list row opens the
  asset instead (navigates away).
- Text-only references drift: "six identical teal scouts" came back as soldier minions with caps. Always attach
  the character sheet (first clip) or a saved frame (every later clip).
- **Consistency trick:** open clip 1 → jump to its end (⏭) → **Save frame** (icon top-right of the player) → it
  becomes an image asset "Saved frame from …". Attach it to every next prompt and say "use the attached saved frame as
  the FIRST FRAME (same characters, table, camera, lighting; locked-off camera)".
- **Extend** (the + after a clip on the timeline) only offers Veo 3.1 Lite. For Omni, use saved frames instead.

## Checking a clip, saving a frame
- Click a grid tile → editor (`/edit/<id>`): player, timeline, "Describe how to edit this video".
- Do not judge motion by stepping frames in Flow: screenshots time out while the player runs. Download the clip
  (with the user's OK) and run `clip_tools.mjs sheet` locally.

## Downloading
- Ask the user first: name the files, where they go, rough size. One "yes" covers the files you named.
- Download icon (`find "Download media"`) → menu: 270p GIF, **720p original**, **1080p upscaled** (fast for 4-6 s
  clips, 1920×1080 at 24 fps, with an audio track), 4K (paid upgrade). Images: 1K / 2K upscaled.
- The download icon on a list row (left of undo/delete, tooltip "Download batch") saves a zip of that generation's
  images at 1K, no menu: fine for icon sheets; open the editor for 2K. Measured 2026-10-16.
- Flow asks for one upscale at a time ("refrain from multiple upscaling jobs"): download clips one after another.
- Files land in the user's Downloads as `<asset title>_<timestamp>.mp4`; copy them into the project with literal
  paths (`cp`; the dcg hook blocks `mv` with variables), named by beat (`c1_seats.mp4`).

## Downloading many clips (measured 2026-10-17)
- One at a time: open a clip's editor, Download media -> 1080p upscaled, wait until the file is in Downloads (not just
  Flow's "downloaded" toast), then Right arrow to the next clip (refs stay the same between clips). Queued upscales are
  dropped silently.
- If Flow says "downloaded" but no file appears (even after allowing automatic downloads), Edge is holding them: ask the
  user to close and reopen Edge, then retry; it worked at once.
- Keep the Flow tab the selected tab: a background tab in the MCP group freezes (screenshots and clicks time out).
- Flow clips can contain a garbled brand logo (a laptop lid) or a character that changes shape mid-clip: check each
  clip's sheet for both before using it.
- 2026-10-18/19: "1080p Upscaled" failed ("Upscaling failed!"); 720p original downloads fine (upscale locally with
  ffmpeg lanczos). The grid row's "Download batch" button on a video saves `download (N).zip` holding the 720p mp4:
  one click per clip, check which clip each zip holds (`unzip -l`) before naming it, unzip into its own folder.
- 2026-10-18: after several fast prompts in one session Flow answered "We noticed some unusual activity... browser
  extensions that modify the page" and refused the clip. That is bot detection: stop, tell the user, let them click
  "Try again" or send the prompt themselves; pace later prompts (one clip, wait for its card, approve, then the next).

## When the page freezes
Symptoms: "CDP Page.captureScreenshot timed out", "Script injection timed out", `video` elements not found.
1. `navigate` to the same URL again, wait 5-8 s.
2. Still frozen: `tabs_create_mcp`, close the old tab, open the project URL in the new tab.
3. Prefer `find` / `read_page` / `javascript_tool` over screenshots while the grid is heavy.

## Uploading a local file
Asset picker → **Upload media**. If a native file dialog would open (it can't be driven), catch the file input
first, then attach with `file_upload` (10 MB limit per call; re-encode bigger videos with `-crf 22`):
```js
const orig = HTMLInputElement.prototype.click;
HTMLInputElement.prototype.click = function () { if (this.type !== "file") return orig.call(this); this.id = this.id || "claude-file-input"; if (!this.isConnected) document.body.appendChild(this); };
```
Run it with `javascript_tool`, click the upload control, `find "file input"`, then `file_upload` with its ref.

## Image batches (10+ stills in one project)
Measured 2026-10-10 (Pro plan, 10 blog covers × 2 variations, Chrome):
- **Nano Banana images cost 0 credits on Pro**: no confirm card appears, so there is nothing to approve (videos still show one).
- **Style consistency:** make the first image ×2, pick one, then attach it to every later prompt ("exactly the same
  illustration style … style reference only, do not copy its scene"). In the asset picker, type its name in
  **Search assets** so it is the only row, then **Add to prompt**. 10 different scenes stayed one coherent set.
- **"Failed" after a reload is often false:** reloading while a job runs shows "Failed … try again" in the chat, but the
  images still arrive in the grid 30-60 s later. Check the grid before retrying.
- **The project page degrades past ~20 images:** screenshots, `find` and scripts time out ("renderer frozen",
  "document_idle"). Every frozen Flow tab keeps loading in the background and slows the next one: never leave several
  open. Closing a tab can drop the whole MCP tab group, so point an old tab at another site instead of closing it.
- **Typing and sending:** focus the prompt box with a real click on its coordinates (a `ref` click or JS `focus()` may
  not register, and the typed text then never reaches the app). Send with a real click on the arrow. JS `.click()` on
  "Start generation" does nothing. Check the box is empty afterwards (JS `textContent.length === 0`) before waiting.
- **Downloading many images:** open one image's editor (`/project/<id>/edit/<assetId>`). A fresh editor load is light.
  Download icon → **2K** (upscaled 2752×1536, 30-150 s each, one at a time) or **1K** (original 1376×768, instant).
  **Left/Right arrow keys** step to the newer/older image, and the URL shows its asset id. Once the top strip has
  loaded every thumbnail the page freezes again, so step with the arrows to collect ids, then reload each `/edit/<id>`
  and download. The strip re-centres on every selection, so never click strip thumbnails by remembered coordinates.
  Files land as `<title>_2K_<timestamp>.jpg`, and both variations share a title: confirm each pick on a local contact sheet.
- Grid and editor image URLs are signed (`flow-content.google`); the browser extension blocks reading them, so
  in-page `fetch` downloads are not an option. Use the Download menu.

## Driving the desktop with Windows-MCP
Windows-MCP (`mcp__Windows-MCP__*`: Snapshot, Screenshot, Click, Type, Shortcut, Scroll, Wait) moves the real mouse and
keyboard on the user's Windows desktop. Checked 2026-10-25: it sees every window; not yet measured on a full Flow job.
- **Use it for what the extension can't do:** native file pickers (Upload media without the file-input trick), the
  Save-as dialog of a download, and the Flow Tools builder (a cross-origin iframe the extension can't script).
  `Snapshot` with `use_dom=True` lists a page's elements in Edge; `Screenshot` is the fast look.
- **It takes over the user's screen.** Only while the user is away or has agreed; one driver at a time (never Claude in
  Chrome and Windows-MCP on the same tab together). Bring Edge forward first with `App` mode `switch`.
- **Not a way around Flow's "unusual activity" check.** When Flow refuses, the answer is pacing (the Shot List tool with
  its delays, or the user generates by hand), never a different driver, a new chat or a new account to slip past it.
- The same spending gate holds: read each confirm card and click **Approve**, never "Always approve".
