# Which browser tool, and the optional add-ons

## Contents
- Pick the tool
- What each built-in tool is good and bad at
- Optional add-ons (install only with the user's yes)
- Not for us

Sources: code.claude.com/docs (chrome, desktop, computer-use), github.com/microsoft/playwright-mcp,
github.com/microsoft/playwright-cli, github.com/vercel-labs/agent-browser,
github.com/ChromeDevTools/chrome-devtools-mcp, playwright.dev.

## Pick the tool

| Task | Tool |
|---|---|
| Act as the user on a site they're signed into (GHL, Skool, Gmail, Drive, admin panels) | **Claude in Chrome** (`mcp__claude-in-chrome__*`) |
| Your own app on localhost, a static page, a PDF, or a public site that needs no identity | **Claude desktop browser pane** (`mcp__Claude_Browser__*`) |
| A public page you only need to read | WebFetch or Agent-Reach first, a browser only if the content is rendered by JS |
| Bulk reading of many public pages, or the same flow repeated | A Node script that calls the site's JSON or uses `fetch` with pacing; or playwright-cli (optional add-on) |
| Native Windows apps | Windows-MCP or computer use. Browsers are **view-only** there, so never drive a browser that way |
| Performance, memory or deep network debugging of our own app | Chrome DevTools MCP (optional add-on) |

If a tool is "deferred", load its whole set in one ToolSearch call, for example:
`select:mcp__claude-in-chrome__tabs_context_mcp,mcp__claude-in-chrome__navigate,mcp__claude-in-chrome__computer,mcp__claude-in-chrome__read_page,mcp__claude-in-chrome__find,mcp__claude-in-chrome__form_input,mcp__claude-in-chrome__javascript_tool,mcp__claude-in-chrome__get_page_text,mcp__claude-in-chrome__tabs_create_mcp,mcp__claude-in-chrome__file_upload,mcp__claude-in-chrome__read_network_requests,mcp__claude-in-chrome__read_console_messages`

## What each built-in tool is good and bad at

**Claude in Chrome**
- **Good:**
  - the user's real logins.
  - `read_page` and `find` refs, `browser_batch`, and `file_upload` (up to 10 MB a file).
  - Console and network logs, GIF recording.
- **Bad:**
  - The connection drops in long sessions; reconnect with `/chrome`.
  - JS `alert`/`confirm`/`prompt` dialogs freeze it, so the user has to dismiss them.
  - It stops rendering when the window is in the background, so ask the user to bring it
    to the front.
  - It's their real profile, so the stakes are higher.

**The Claude desktop browser pane**
- **Good:**
  - A clean profile, with the option to keep cookies.
  - Previews dev servers from `.claude/launch.json`.
  - the user can sign in there themselves.
- **Bad:**
  - Each new site needs an approval.
  - Screenshots and clicks time out when the tab isn't fronted, so run `tabs_select` first; `resize_window`
    forces a repaint.
  - A page can't `fetch` localhost (Chrome's local-network protection).
  - Clipboard writes are refused.
  - No crop zoom on screenshots.
  - `javascript_tool` stops at about 45 s.

**Both:**
- Prefer `get_page_text` and `read_page` to screenshots.
- A full navigation inside a `javascript_tool` call loses its result.
- Safety classifiers can refuse a first write in a connected app. Ask the user for a scoped yes; never route
  around the refusal.

## Optional add-ons (install only with the user's yes)

Installing runs code from npm, so ask first. Name the package, what it adds and where it installs.

| Add-on | Install | Adds | Pick when |
|---|---|---|---|
| **playwright-cli** (Microsoft): **installed**, v0.1.22, with its skill in `~/.claude/skills/playwright-cli` | `npm install -g @playwright/cli@latest`, then `playwright-cli install --skills --global` | Token-light snapshots with refs; sessions; saving and loading `storageState`; network requests and bodies; traces, video, recording to code | Repeatable flows, bulk headless work, evidence (traces, video), testing our own apps |
| agent-browser (Vercel) | `npm install -g agent-browser`, then `agent-browser install` | Rust CLI, `snapshot -i` refs `@e1`, `batch --json`, profiles | The same job as playwright-cli. Pick one, not both |
| Playwright library | `npm init -y` then `npm i -D playwright` in a project folder (never in `$HOME`), then `npx playwright install chromium` | Full scripts: `setInputFiles`, `waitForEvent('download')`, `dragTo`, `frameLocator`, tracing | A flow worth keeping as a script |
| Chrome DevTools MCP (Google): **installed**, v1.10.1, user scope (all projects), tools `mcp__chrome-devtools__*` in new sessions | `MSYS_NO_PATHCONV=1 claude mcp add --scope user chrome-devtools -- cmd /c npx -y chrome-devtools-mcp@latest --isolated --no-usage-statistics --no-performance-crux --redact-network-headers --screenshot-format jpeg --screenshot-max-width 1280` | Performance traces, Lighthouse, heap snapshots, network detail with source-mapped console errors | Debugging our own app's speed, memory, network or console errors |
| Anthropic `webapp-testing` skill | `/plugin marketplace add anthropics/skills` | Python Playwright pattern with `with_server.py` | Scripted checks of our own app |

**playwright-cli on this machine** (smoke-tested):
- **Use the installed browser:** `playwright-cli -s=<name> open <url> --browser msedge` (or `chrome`). No
  `install-browser` is needed.
- **It runs headless by default.** Add `--headed` when the user should watch.
- **`file://` is blocked.** Serve the folder with `python -m http.server <port> --bind 127.0.0.1` (run it in
  the background, and stop it after).
- **The loop:**
  1. `snapshot --raw` gives refs (`e2`, `e3`); `find "Save"` searches the snapshot.
  2. `fill e2 "text"`, `click e3`, `eval "document.title" --raw`.
  3. After every change, the output links a fresh snapshot.
- **Its files:** it writes snapshots and console logs to `.playwright-cli/` in the **current folder**. Run
  it from the scratchpad, never from a repo (or add the folder to `.gitignore`).
- **Sessions:**
  - Always name the session with `-s=<name>` and `close` it when done.
  - `list` shows the open sessions; `kill-all` clears zombies.
  - Headless sessions stop after 1 h idle.
- **Profiles:**
  - It uses its own profile, not the user's logins. `--persistent` / `--profile <dir>` keep a separate
    profile.
  - `state-save` writes cookies to a file. Keep it in the scratchpad, never commit it, and delete it
    after.
- **Recording:** `recording-start`, then `recording-stop`, turns a manual flow into Playwright code to keep
  as a script. `tracing-start`/`tracing-stop` and `video-start`/`video-stop` produce evidence.
- **Same rules as every browser:** Must hold applies (the browser-operator guard covers `playwright-cli`
  commands run through Bash). The official `playwright-cli` skill covers command details; this skill decides
  when to use it and the safety rules.

**Chrome DevTools MCP on this machine:**
- It launches its **own temporary Chrome** (`--isolated`), with no logins, and deletes the profile on close.
  It never uses the user's Chrome, so use it for our own apps and public pages, not signed-in work.
- **Privacy:** no usage statistics or CrUX lookups are sent to Google, and sensitive headers are redacted.
- **Files it writes** (traces, screenshots) are limited to the OS temp folder.
- Don't switch on `--autoConnect` (attaching to the user's real Chrome) without their yes. It exposes every tab
  and login to the tools.
- Check it with `claude mcp get chrome-devtools`, and remove it with `claude mcp remove chrome-devtools -s user`.

**Notes:**
- `storageState` files and HAR files hold cookies. Keep them in the scratchpad, never commit them, and delete
  them when done.
- Never start Chrome with `--remote-debugging-port` on the user's main profile. Use a separate
  `--user-data-dir`, as `scripts/test-kit.mjs` does.
- The `claude` CLI is on PATH in the Bash tool (`~/.local/bin/claude`). With the user's
  explicit request, `claude mcp add --scope user …` works from here. New servers load in **new** sessions
  only.

## Not for us

- **browser-use Cloud and Skyvern Cloud** sell CAPTCHA solving, stealth browsers and residential proxies,
  all of which exist to evade bot detection. They're forbidden. The open-source browser-use and Stagehand
  add little inside Claude Code.
- **Stealth plugins**, user-agent spoofing to get past blocks, and proxy rotation.
- **Unofficial "API" scrapers** that need a login to a service (e.g. Skool scrapers on Apify).
