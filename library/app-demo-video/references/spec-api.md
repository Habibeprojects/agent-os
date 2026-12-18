# Demo spec reference

## Contents
- Command line
- Top-level fields
- Scenes
- The `d` helpers (inside `run` and `start`)
- Engine exports (for the spec file)
- Outputs
- How long a run takes
- Troubleshooting

A spec is an ES module whose default export is the config object (or a function returning it).
Start from `templates/demo.spec.mjs`; the full worked example is `templates/example-app.spec.mjs`.

## Command line
```
node $HOME/.claude/skills/app-demo-video/scripts/run.mjs <spec> [--dry] [--draft] [--lang code|all|a,b] [--only a,b] [--no-cache] [--headed]
```
| Flag | Use it for |
|---|---|
| `--dry` | Voice only: scene lengths, chapters, minimum video length. Seconds, not minutes. Iterate on wording here. |
| `--draft` | Previews: x264 `veryfast` (2.7× faster encoding measured on a 2-core laptop). Leave it off for the final video. |
| `--lang` | With a `languages` block: one code, a comma list, or `all`. Default: the first language. |
| `--only` | Re-record just some scenes while fixing them (the output is a partial video). |
| `--no-cache` | Regenerate every voice clip (normally unchanged lines are reused from `~/.cache/app-demo-video/tts`). |
| `--headed` | Watch the browser while it records. |

## Top-level fields
| Field | Default | Meaning |
|---|---|---|
| `baseUrl` | required | App origin. `d.goto("/path")` resolves against it. |
| `scenes` | required | Ordered scenes (below). |
| `goal` | – | Informational: onboarding, sales, investor, release, social, support, internal. |
| `output` | `demo-video-out` | Output folder (wiped each run; per-language subfolders with `languages`). Put it in `.gitignore`. |
| `fileName` | `walkthrough.mp4` | Final video name; `-<lang>` is appended per language. |
| `viewport` | `desktop` | `desktop` 1280×720, `hd` 1920×1080, `laptop` 1440×900, `mobile` 390×844, `vertical` 540×960 (9:16), `square` 720×720, or `{ width, height }`. |
| `browser` | `{}` | Extra Playwright context options: `timezoneId`, `locale`, `colorScheme: "dark"`, `geolocation`… |
| `voice` | edge / Andrew | `{ engine, name, rate, pitch, volume, sapiName, sapiRate }`, see voices.md. Gemini: `{ engine: "gemini", model: "gemini-3.8-flash-tts", name: "Charon" \| "voice_…", style: "delivery instructions" }`, needs `GEMINI_API_KEY`. |
| `darija` | `false` | Set it on a language (`languages.ar.darija: true`) to join Darija one-letter particles (ف و ل ب ك) to the next word, in the voice and the subtitles. See voices.md → Moroccan Darija. |
| `pronounce` | `{}` | `{ written: spoken }`, e.g. `{ "TaskPair": "Task Pair", "SaaS": "sass" }`. Whole words only. The voice says the spoken form; subtitles keep the written one. |
| `languages` | – | `{ en: { voice, subtitleLanguage, pronounce, fileName }, fr: {…} }`. Then `say` and `chapter` may be `{ en: "...", fr: "..." }`. Each language records separately (timings differ). `d.lang` tells scenes which one is running (e.g. to switch the app's locale). |
| `subtitles` | `soft` | `soft` = selectable track + `.srt`; `burn` = drawn on the video; `none`. |
| `subtitleSize` | auto | Only for `burn`. Canvas units (≈14 at 16:9, ≈9 vertical). |
| `subtitleMaxChars` | 30 portrait / 60 landscape | Only for `burn`: captions are split into single lines of at most this many characters, timed by length (two-line boxes overlap). The `.srt` keeps full sentences. |
| `subtitleMargin` | 58 portrait / 18 landscape | Only for `burn`: distance from the bottom in canvas units. Portrait sits higher so TikTok/Reels/Shorts buttons don't cover the captions. |
| `subtitleBox` | `&H70000000` | Only for `burn`: caption box colour, ASS `&HAABBGGRR`. The default is see-through; `&H00161211` is solid dark (busy app screens showed through). One box is drawn behind the whole line (libass BorderStyle 4). |
| `cursorStep` | `18` | Pixels per mouse-move step of the visible cursor's glide. Larger is quicker (40 halves the 1-2 s a long glide takes, for tightly timed scenes). |
| `subtitleLanguage` | `eng` | ISO 639-2 code; labels the subtitle and audio tracks. |
| `music` | `null` | `{ file, volume: 0.12, duck: true, fadeIn: 1.5, fadeOut: 2.5 }`. Loops under the voice, ducks when someone speaks, fades in and out. Only use music you're licensed to use. |
| `loudness` | `-16` | Integrated LUFS target (web/YouTube standard). `null` disables normalisation. |
| `quality` | `final` | `final` (x264 slow, crf 20) or `draft` (veryfast, crf 26). `--draft` overrides. |
| `encoder` | `x264` | `videotoolbox` (Mac hardware, very fast), `nvenc` (NVIDIA), `qsv` (Intel). Falls back to x264 automatically if unavailable or failing. |
| `crf` | by quality | Override x264 quality (lower = bigger and sharper). |
| `thumbnail` | `true` | JPG thumbnail: default 1.5 s into scene 2, or `{ scene, offset }`. `false` to skip. |
| `gif` | `false` | `true` or `{ scene, offset, seconds: 8, width: 640, fps: 12 }`: a looping preview for a README or social post. |
| `cursor` | dark arrow, purple ripple | `{ color, ripple, rippleBorder, show }`. |
| `typingDelayMs` | 38 | Visible typing speed. |
| `gapMs` | 450 | Pause after each scene's narration. |
| `tailMs` | 1200 | Hold on the last frame. |
| `ttsConcurrency` | 6 | Voice clips generated at once (one Python process). |
| `cache` | `true` | Reuse identical narration (same text, voice, speed, pitch) across runs. |
| `headed` | false | Show the browser while recording (`--headed`). |
| `setup({ newContext, browser, env, baseUrl, lang })` | – | Off camera, before recording: seed demo data, etc. |
| `cleanup({ … })` | – | Off camera, after recording, **even when a scene fails**: remove everything setup and the scenes created. |
| `start(d)` | `d.goto("/")` | First frame, on camera, before scene 1. |

## Scenes
```js
{ id: "create-task",            // unique; used for --only and file names
  chapter: "Creating a task",   // optional chapter marker (string or { en, fr }); consecutive scenes with the same
                                //   title make one chapter, and the run warns when a chapter is under 10 s (YouTube
                                //   then ignores the whole list)
  say: "Narration text…",       // spoken + subtitled (string or { en, fr }); omit for a silent scene
  run: async (d) => { … },      // actions performed while it is spoken
  voice: { name: "…" },         // optional per-scene voice (a second speaker)
  audio: "vo/03.mp3",           // optional: a human recording instead of TTS; a vo/03.srt beside it gives the
                                //   captions' real times (without it they are spread over the whole file, silence
                                //   included, and run early when the file starts with a pause)
  minMs: 4000,                  // optional: hold at least this long
  gapMs: 800 }                  // optional: pause after narration
```
Scene length = max(narration + gap, minMs, time the actions take).

## The `d` helpers (inside `run` and `start`)
| Helper | Does |
|---|---|
| `d.page` | The Playwright `Page`, for anything custom (`d.page.getByTestId`, `waitForResponse`…). |
| `d.lang` | The language being recorded (or `null`). |
| `d.goto(pathOrUrl)` | Navigate and wait for the network to settle. |
| `d.moveTo(target)` | Glide the visible cursor to the element (scrolls it into view). |
| `d.click(target)` | Move + click with a ripple. |
| `d.type(target, text, { delay, clear })` | Click the field and type visibly. |
| `d.fill(target, value)` | Move there and set the value at once (passwords, dates, long text). |
| `d.choose(select, optionText)` | Move to a native `<select>` and pick by visible text (string or RegExp). |
| `d.scroll(dy, steps)` | Smooth scroll (negative = up). |
| `d.navClick(target, url)` | Click a link and wait for the URL (`"/path"`, glob, or RegExp). |
| `d.press("Control+K", { ms })` | Press keys and show them as on-screen keycaps. |
| `d.highlight(target, ms, color)` | Outline an element to point at it without clicking. |
| `d.callout(target, text, { ms, position, bg, fg })` | Speech-bubble note next to an element. Returns after 0.4 s; the bubble stays up for `ms` (default 2800) while the next actions run, so add `d.pause` only if nothing else happens. `position`: `auto` (below when there's room), `below`, `above`. Use `above` when it would cover the next field. |
| `d.zoom(target, { scale, ms, duration, parkCursor })` | Smooth zoom into an element. `duration` = each zoom animation (700 ms in, 700 out), `ms` = hold while zoomed (2200); total ≈ ms + 2×duration. The cursor is first parked just off the element (`parkCursor: false` keeps it). Don't click while zoomed. |
| `d.exists(target)` | True if present (for optional steps that depend on live data). |
| `d.titleCard({ title, subtitle, ms, bg, fg, logo })` | Full-screen card on a blank page. `logo` is an image path (only its opaque pixels show; check it contrasts with `bg`). `ms` (default 800) is an extra hold: the scene already stays for its narration. Make it the first action of its scene; `d.goto` afterwards returns to the app. |
| `d.pause(ms)` | Wait. |
Helpers that point at an element (`moveTo`, `click`, `highlight`, `callout`, `zoom`) centre it first when it sits within
10% of the top or 18% of the bottom, where sticky headers and phone nav bars would cover it.
Mobile apps: navigate through the bottom bar (`nav[aria-label=…] a[href=…]`), and start signed in by saving a session
in `setup` with `browser.newContext()` and passing `browser: { storageState: file }` (see the two-account example spec).
`target` is a CSS/Playwright selector string or a Locator. Prefer `getByTestId`, `getByRole`,
and labels over CSS classes.

## Engine exports (for the spec file)
`loadEnvFile(path)`, `env(name)`, `recordDemo(spec, { dry, draft, lang, only, noCache })`,
`recordAllLanguages(spec, opts)`, `VIEWPORTS`.

## Outputs (`output/[lang/]`)
| File | What |
|---|---|
| `<name>.mp4` | H.264 + AAC, faststart, chapters and a subtitle track embedded (when used) |
| `<name>.srt` | Subtitles (upload to YouTube or share) |
| `<name>.chapters.txt` | YouTube-ready chapter list (paste into the description) |
| `<name>.thumbnail.jpg` | Thumbnail |
| `<name>.preview.gif` | Looping preview (when `gif` is set) |
| `contact-sheet.png` | 24 frames across the video, for QA |
| `summary.json` | Length, size, loudness, per-scene timeline, and how long each generation step took |
| `audio/` | Per-scene narration; `raw.webm` is the silent capture; `FAILED-<scene>.png` if a scene failed |

## How long a run takes
Total ≈ video length (recording is real time) + voice (≈5–10 s; ≈2 s when cached) + your
setup/cleanup + encoding (final ≈ 0.4× the video length on a 2017 dual-core laptop, draft ≈ 0.15×;
much less on a modern Mac, especially with `encoder: "videotoolbox"`). `summary.json → generation`
records the real split for every run.

## Troubleshooting
| Symptom | Fix |
|---|---|
| `Playwright is not installed in this project` | `npm i -D playwright && npx playwright install chromium`, run from the project root. |
| `edge-tts is not installed` | `python -m pip install edge-tts`, or use `voice.engine: "sapi"`. |
| `edge-tts failed … NoAudioReceived` | Wrong or retired voice name; check with `voices.mjs`. |
| `scene "x" failed … FAILED-x.png` | Look at the screenshot; usually a selector changed or data isn't there. Fix, then `--only x`. |
| `← long silence` warnings | Lengthen `say`, use `d.fill` instead of `d.type` for long text, or lower `typingDelayMs`. |
| A scene has no translation for a language | Add it to `say: { … }`, or record only the languages you have (`--lang en`). |
| Element hidden behind a sticky header | `d.scroll(-100)` before clicking, or target a different element. |
| Title card unstyled or showing "Application error" | Always use `d.titleCard` (it switches to a blank page first); don't `setContent` over the live app. |
| Logo missing on a title card | The image is transparent where you expect colour, or matches the background; try it on another `bg`. |
| EPERM deleting the output folder | Something (a shell, a player) has the folder open; close it or change `output`. |
| Dates in the video look wrong | Set `browser.timezoneId` to the app's zone and compute seed dates in that zone. |
| Hardware encoder warning | Expected when that GPU encoder isn't present; the video is encoded with x264 instead. |
