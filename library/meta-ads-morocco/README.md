# meta-ads-morocco

A Claude skill for Meta (Facebook and Instagram) ads in Morocco: audit of old ads, research, the ideal customer from real words, creative ideas with a kill test, strategy, Darija / French / English copy, creatives from real footage and Google Flow with quality control, draft builds in Ads Manager through the browser with approval, daily decisions, a weekly client report and a learning ledger.

## What is in this folder

| Path | What it is |
|---|---|
| `SKILL.md` | The skill: approval gate, rules, files, the four checklists (audit, new campaign, daily check, boost) |
| `install.sh` | Installs or updates the skill, its agents and the Python packages |
| `agents/` | Ten specialists: auditor, researcher, customer, creative director, strategist, copywriter, creative producer, critic, launcher, analyst |
| `references/` | Fifteen playbooks and the season calendar |
| `scripts/` | Python tools and the money guard (`guard_money.mjs`). `scripts/parked/` holds the old paid-API generators, not used |
| `templates/` | Brief, brand, customer, ideas and shot-list templates |
| `examples/` | Sample exports, sample audit files, a worked customer and idea set (`insight_sample.json`, invented operator), a drawn-mock example |
| `evals/` | Test prompts, the baseline run, and `test_skill.py` |
| `fonts/` | Put Cairo or Tajawal `.ttf` files here for better-looking Arabic |

No client data lives here. Each client has a workspace in their own project folder (`scripts/workspace.py init`).

## Install

```
sh install.sh
```
copies the skill to `~/.claude/skills/meta-ads-morocco`. To keep it in a skills library and link it from there:
```
sh install.sh --library "<your skills library folder>"
```
Either way it also copies `agents/*.md` to `~/.claude/agents/`, builds `.venv` inside the installed skill with `pillow`, `arabic-reshaper` and `python-bidi`, and runs the self-test. It never deletes: what it replaces is moved to a `-backup` folder beside the parent folder. `--dry-run` shows what it would do. Run it again after any update, then start a new Claude Code session.

Also needed, installed by you:
- `ffmpeg` and `ffprobe` for video: `brew install ffmpeg` (macOS) or `winget install Gyan.FFmpeg` (Windows). If they live somewhere else, set `FFMPEG` and `FFPROBE` to their full paths.
- Node 18 or newer, for the money guard.
- Three other skills: `browser-operator`, `google-flow`, `video-voiceover`.
- Fonts (optional, better-looking Arabic): put `Cairo-Bold.ttf` and `Cairo-Regular.ttf` (Google Fonts) in `fonts/`.
- Voice with `gen_voice.py` is optional and needs a paid ElevenLabs plan and `ELEVENLABS_API_KEY` in the environment. Keys stay in environment variables, never in chats or files.

**Windows:** `install.sh` needs Git Bash. Without it: copy the folder to `%USERPROFILE%\.claude\skills\meta-ads-morocco`, copy `agents\*.md` to `%USERPROFILE%\.claude\agents`, and run `pip install pillow arabic-reshaper python-bidi`. Write `python` where this folder says `python3`.

The image scripts (`text_overlay.py`, `creative_qa.py`) use the packages from the Python that runs them, or from the skill's own `.venv` when that Python does not have them.

## The money guard

`scripts/guard_money.mjs` runs as a PreToolUse hook. It is declared in two places: the frontmatter of `SKILL.md` (active from the moment the skill is used in a session) and the frontmatter of `agents/ads-creative-producer.md` (active whenever that agent runs, because the Claude Code docs do not say that a skill's hooks reach its sub-agents). Both call `$HOME/.claude/skills/meta-ads-morocco/scripts/guard_money.mjs`, so the skill has to be installed at that path.

What it blocks: the parked API scripts, Gemini / Vertex image and video models, Higgsfield, and Flow video tools or `gen_voice.py --approved` when no Gate 3 approval was logged in the last 24 hours. Flow images cost no credits and pass. It cannot see a click in a browser. Test it: `node scripts/guard_money.mjs --test`.

## Use it

Ask in plain words: "Audit our old ads", "New campaign for <offer>", "What are competitors running for <category>?", "Who is our ideal customer?", "Our ads all look the same, give us better ideas", "Is this offer worth advertising?", "Check these creatives", "How are the ads doing?".

New client:
```
python3 scripts/workspace.py init --dir "<client project folder>/meta-ads" --brand "<name>"
```

## Try the tools without spending anything

```
python3 scripts/unit_economics.py cod --price 249 --cogs 70 --shipping 35 --return-cost 20 --confirm-rate 0.60 --delivery-rate 0.75
python3 scripts/test_plan.py --daily-budget 1500 --target-cpr 38 --concepts 5
python3 scripts/account_audit.py --ads examples/audit_ads_sample.csv --target-cpr 25 --breakdown placement=examples/audit_placement_sample.csv --tags examples/audit_tags_sample.csv
python3 scripts/daily_brief.py --file examples/export_sample.csv --yesterday examples/export_yesterday_sample.csv --target-cpr 25 --orders examples/orders_sample.csv --breakeven-delivered 85
python3 scripts/policy_scan.py --text "واش كتعاني من السكري؟ علاج نهائي"
python3 scripts/text_overlay.py --size 4x5 --out test.png --headline "الدفع عند الاستلام" --cta "اطلب دابا" --badge "199 درهم"
python3 evals/test_skill.py
```
The self-test ends with `ALL PASS`, or with `PASS, BUT N SKIPPED` and what could not be tested on this machine. `--strict` makes a skip an error.

## What has and has not been tested

| Tested | Where | Not tested yet |
|---|---|---|
| Economics, test plan, decision engine, daily brief, ledger, policy scan, text overlay (Arabic and French), creative QA, stills video, landing audit | Windows, Python 3.13, 21 Nov 2026 | `gen_voice.py` against the live ElevenLabs API |
| All of the above again, plus account audit, daily brief with yesterday, weekly report, ledger import, workspace, money guard self-test (`evals/test_skill.py`: 200 checks pass). Arabic overlay drawn with system fonts; stills video and video QA with ffmpeg given through `FFMPEG` / `FFPROBE` | macOS, Python 3.15, 21 Nov 2026, on sample data | Any step inside Ads Manager, Events Manager or Account Quality |
| Ad Library research in the browser, without login | Windows, 21 Nov 2026 | The Google Flow path for ad creatives |
| After the 27 Nov 2026 fixes: `evals/test_skill.py` 239 checks pass, none skipped, with the image scripts running from the skill's `.venv`; `install.sh` run against temporary folders (first install, update, plain install); money guard self-test | macOS, Python 3.15, 27 Nov 2026 | The guard hook inside the producer agent (it fires in the main session; the agent's own copy has not been triggered yet) |
| `install.sh --library` on the real folders: link, 8 agents, `.venv`, self-test all pass. With the skill invoked in a live session, the guard blocked a parked script and let a free script run | macOS, 27 Nov 2026 | |
| The five eval prompts with the skill read by a fresh agent (plans only); Critic and Strategist compared on Sonnet and Opus (`evals/prompts.md`) | 27 Nov 2026 | Whether the description alone triggers the skill; the other six agents' models |
| Customer card, idea engine, frame test and hook check: run on three real briefs by fresh agents and compared blind with the old version, 8 of 9 judges preferred the new set in the last two rounds, by small to clear gaps (`evals/prompts.md`) | macOS, 16 Dec 2026 | Any of these ideas with real spend; the Darija read by a native speaker; the two new agents called by name after install |

The account audit has run on invented sample files only, never on a real export. Treat its first real run as a test: check that it found every column and picked the right business result.

Nothing has been published and no money has been spent.
