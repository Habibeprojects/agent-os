---
name: story-serial
description: Produces vertical AI short series for TikTok, Reels and Shorts - five connected 93-second episodes, or a shorter one-off - with a fixed original cast (fruits, animals, objects, organs, robots, monsters, people) speaking the user's language or dialect, made in Google Flow (Veo 3.1 - Lite or Omni 1.2 Flash). Plans the story first (premise gate, five-episode map, cliffhangers), writes the script, builds copy-ready prompts, checks every clip, keeps a credit ledger against an agreed limit and assembles the film. Use when the user asks for an AI series, a story serial, a talking-fruit, animal, object or organ drama, a micro-drama, "episode 2" of a series, a dialogue story in Darija, Saudi, Iraqi or any dialect, French or English, or only the script and prompts for one. Also holds PLAYBOOK.md, the guide for people. Not for explainers, product films or game devlogs.
hooks:
  PreToolUse:
    - matcher: "Bash|PowerShell|Write|Edit"
      hooks:
        - type: command
          command: "sh -c 'f=\"$HOME/.claude/skills/story-serial/scripts/guard_policy.mjs\"; [ -f \"$f\" ] || exit 0; node \"$f\"'"
    - matcher: "mcp__flow__flow_generate"
      hooks:
        - type: command
          command: "sh -c 'f=\"$HOME/.claude/skills/story-serial/scripts/guard_spend.mjs\"; [ -f \"$f\" ] || exit 0; node \"$f\"'"
---

# Story serial

- No Flow credit is spent before the user says yes to the script and to a credit limit. The limit goes in BRIEF.md
  and `series.budget_credits`. At 80% of it, stop and ask. Never post, commit or push without a yes.
- Ask, never assume: character category, language and dialect, video tool, format (Stage 0). The language is
  locked for the whole series.
- Story before production: a premise that passes the gate, then `series.json`, then the script. No picture or clip
  is made for an episode whose lints fail. Move scenes forward in 3-4 continuous blocks (no location ping-pong,
  show cause before characters talk about it, verify witness/prop continuity and exact next-episode cliffhanger
  handoff). Keep Arabic dialogue crisp (<= 11 words solo, <= 14 exchange) so every 8 s clip keeps a 2-3 s visual beat.
- Locked character voices: for multi-episode series where character voice consistency matters, prefer
  `series.voice_mode: "external"` (`make_voices.py` + `sync_voices.py` with distinct `tts_voice` per character) over
  native Flow audio, which drifts in pitch across clips. Never trim a clip earlier than `speech_end`.
- Retention is checked, not hoped for ([references/retention.md](references/retention.md)):
  - an action you can see in second 1, the premise as the first sentence, and `hook_text` on screen;
  - lines fill 75 % of the runtime or less, faces react, and the plot is shown, never explained to nobody;
  - no end card: the film ends on the cliffhanger picture with `card.question`.

  `finish_film.py` makes the delivered film (dead tails cut, captions, speed). Then `retention_check.py` must PASS.
- Every 8 s clip is 2-4 shots with hard cuts (`shots`: size, camera, who, `sfx`), one speaker per shot, never one
  frozen picture. Something new to learn (`learns`) every 15 s or less; at most 3 places and 3-4 faces an episode;
  a sound effect on every hit; the cliffhanger is caused by a character, never by a phone, a faint or chance.
- No keyframes by default (`video_mode: "reference"`): character sheets (`cast/<id>`) and empty place pictures
  (`places/<id>`) go in as reference images. Any image tool can draw them (Flow, Antigravity's own image
  generation, another), as long as a person or agent looks at each one. A keyframe only for a clip that asks.
- Sound: in external-voice mode the clip's own effects and room stay under the voice (`fx_db`, default -4 dB);
  extra effect files go in a clip's `sfx_files`. Gemini TTS voices come from `make_voices.py` and pass
  `voice_check.py` before any clip.
- A fresh agent that saw none of the work scores the finished film once with
  [references/review-rubric.md](references/review-rubric.md); below 8.5 anywhere: fix the 3 lowest, new version.
- Voices: the hero is 3 or more semitones from every other character. A take outside its pitch band is re-voiced, not
  "flagged for the ear". The voices are locked after episode 1 (`voice_check.py --lock`): same mode, same voice, every
  episode.
- The approved map is locked (`series_lint.py --lock`). No episode before 5 spends `payoff_words`.
- A lint passes by changing the story, never by relabelling beats. Before writing in an episode folder, read
  `WORKING.md`: if another agent wrote it in the last 2 hours, stop and ask.
- A standard series is 5 episodes planned as 93 s of clips. Clip counts and lengths come from `plan_93s.py`, never
  by hand. The delivered film is shorter once `finish_film.py` cuts the dead air (about 70-85 s).
- Original cast only: no known character, real person or brand. Clips come from Google Flow; pictures from Flow or
  any image tool; no text in generated art. Never overwrite a take or a delivered version.
- Report what was checked and how. An agent measures and looks at frames; it does not hear. Voices and dialect are
  judged by a person, so never write "listened" for a check an agent made.

## Needs
- Google Flow with video credits, driven through the `google-flow` skill or a Flow MCP server, or by hand in the
  browser with the playbook below. Numbers: [references/tool-facts.md](references/tool-facts.md).
- `python3` 3.9+, `ffmpeg` and `ffprobe` with libass, Node 18+.
- `pip install faster-whisper numpy scipy` (`librosa` adds pitch); Playwright for `make_cover.py`; a Gemini API key
  in the environment for `make_voices.py` when `voice_mode` is `external`.
- The two hooks above run in Claude Code. In another agent, run `python3 scripts/spend.py <episode.json>` before
  every paid batch and obey the stop line it prints.

## Files
- [references/story-engine.md](references/story-engine.md): intake, premise gate, nine shapes, series map,
  episode anatomy, dialogue rules, safety rules. Read at Stage 0.
- [references/retention.md](references/retention.md): hook, middle, ending, voices and series rules, with the
  measured numbers, how agents fooled the old checks, and which script enforces each rule. Read before Stage 3.
- [references/review-rubric.md](references/review-rubric.md): the blind reviewer's prompt and what to give it.
  Read at Stage 9.
- [references/tool-facts.md](references/tool-facts.md): the one table of lengths, credits and timings.
- [references/episode-schema.md](references/episode-schema.md): `episode.json` and `series.json` fields.
- [references/voices-and-dialect.md](references/voices-and-dialect.md): dialect menu, street speech, voice modes.
  Read before writing a line.
- [references/cast-archetypes.md](references/cast-archetypes.md): cast categories and how to lock a look.
- [references/human-cast.md](references/human-cast.md): realistic people. Read before Stage 2 with such a cast.
- [references/production.md](references/production.md): Stages 2 and 6 to 9 command by command, and the money rules.
- [references/troubleshooting.md](references/troubleshooting.md): symptom, cause, fix.
- [PLAYBOOK.md](PLAYBOOK.md): the guide for people. [evals/prompts.md](evals/prompts.md): tests and run history.
- Examples: [examples/the-receipt/](examples/the-receipt/series.json) (5x93s: `series.json` and the script of
  episode 1; written, never produced), [examples/fridge-escape/episode.json](examples/fridge-escape/episode.json),
  [examples/the-scale/episode.json](examples/the-scale/episode.json),
  [examples/the-scale-people/episode.json](examples/the-scale-people/episode.json) (one-offs, older format).
- `scripts/`: `plan_93s.py`, `series_lint.py`, `story_lint.py`, `make_prompts.py`, `make_voices.py`,
  `sync_voices.py`, `check_clip.py`, `spend.py`, `make_cover.py`, `build_edit.py`, `assemble.py`, `make_bed.py`,
  `review_film.py`, `voice_check.py`, `finish_film.py`, `retention_check.py`, `measure.py` (shared),
  `make_preview.py`, `compare_takes.py`, `face_sheet.py`, `flow_look.cjs`,
  `flow_project_on_account.cjs`, and the hooks `guard_policy.mjs`, `guard_spend.mjs`.

## Workflow
Copy and tick. `E` is the episode's `episode.json`.
```
- [ ] 0 Intake: ask category, language and dialect, tool, format, tone, credit limit, optional reference links.
        Wait for the answers.
- [ ] 1 Premise: pitch 3 on different shapes, each through the premise gate -> the user picks one.
- [ ] 2 Cast and look (free): 3-5 style storyboards -> the user picks -> cast/<id> character sheets (face + front,
        side, back; any image tool); look, short, video_id, signature and voice locked.
- [ ] 3 Series map: write series.json, endings first, with promise, knows per episode and payoff_words ->
        series_lint.py PASS -> the user says
        yes -> series_lint.py series.json --lock. FAIL: fix the map here. A later change needs the user's yes and a
        new --lock.
- [ ] 4 Clip plan: plan_93s.py --tool <tool> -> how many clips of each length (place them in any order).
- [ ] 5 Script: write E with hook_text, card.question, secrets, and per clip shots (with sfx) and learns ->
        story_lint.py E and series_lint.py series.json
        <episodes so far> PASS. FAIL: change the story, not the labels; if the map is wrong, back to 3. Then the
        reader's checklist, then the user reads the lines aloud and agrees the limit. Lines rejected: stay in 5.
        Premise rejected: back to 1.
- [ ] 6 Prompts: make_prompts.py E -> prompts/.
- [ ] 7 Free assets: voice audition (external mode) -> voice_check.py E [--lock ../voices.lock.json] PASS ->
        episode 1 only: the user hears and says yes -> voice_check.py E --lock ../voices.lock.json --write-lock.
        FAIL: another tts_voice or voice words, stay in 7. Then places/<id> (and keyframes only where a clip asks)
        and covers. Look at each one. Wrong: edit the look or still in E, back to 6, redraw that one only.
- [ ] 8 Clips (money): clip 1 alone -> check_clip.py + its strip -> the user hears clip 1. Voice or dialect
        wrong: fix the voice words or switch voice_mode, back to 7. Then wave 1 -> check every take -> wave 2.
        A take fails: change the words, one retake. Ledger at 80%: stop and ask.
- [ ] 9 Film: make_cover.py -> build_edit.py -> assemble.py -> review_film.py PASS -> finish_film.py ->
        retention_check.py on the _final film PASS, and LOOK at its open and end strips. FAIL: the stage its line
        names (dead air: a retake or a cut; voices: 7; speech share: 5), then a new version number. Then the
        blind review (review-rubric.md, a fresh agent, once): every score 8.5+. Then make_preview.py of the _final
        film, and deliver with the HEAR lists of both reviews.
```
Done when both lints pass, every kept take passed `check_clip.py` and its strip was looked at, `voice_check.py`,
`review_film.py` and `retention_check.py` pass, and the user has the preview with the list of what only a person
can judge. A script-only job is done at
Stage 6 with 0 credits spent.

## Forks
- Script and prompts only (the user generates the clips): Stages 0 to 6, then hand over `series.json`,
  `episode.json`, the `prompts/` folder and the playbook.
- Episode 2 to 5 of a running series: skip Stages 0 to 2 and read "Episodes 2 to 5" in story-engine.md (folders,
  a voice the user wants changed, the `answer` opening). A series made before `series.json` existed: write the map
  first (Stage 3) from its bible and the delivered episodes.
- One-off: `series.format: "custom"`, last beat `ending`; Stage 3 is the spine only.
- Realistic people: read human-cast.md before Stage 2.
- Not this skill: 2D explainers, product films, game devlogs.

## Examples
Input: "make me an AI series with talking fruits" -> Stage 0 asks dialect, tool, format and limit -> user: Darija,
Veo 3.1 - Lite, standard, 100 credits an episode -> 3 premises, the user picks the wedding-bill one -> storyboards
and portraits -> `series.json` (lint PASS) -> `plan_93s.py --tool veo-lite` gives 9x8 s + 3x7 s -> episode 1
script (both lints PASS), approved aloud -> prompts, keyframes, clip 1 heard by the user -> two waves, 60 credits
in the ledger -> 93.00 s film, preview and the hear list delivered.

Input: "episode 3" (episodes 1 and 2 exist) -> asks about the voices of episode 2 -> reads `series.json` for
episode 3's role, turn and cliffhanger kind -> clip 1 answers episode 2's cliffhanger -> cast block copied ->
`series_lint.py series.json ep1 ep2 ep3` PASS -> approval, new limit, production.

## Tested on
Sonnet: two fresh script-only runs on 17 Dec 2026 (a new series, and episode 2 of the example). Fable wrote and
checked this version. Not run on Haiku since the stage rewrite. The retention gates (18 Dec 2026) were tested on
the three monster-academy episodes: all three fail on their known faults, and `finish_film.py` took ep 2 to a
PASS. The shot, reference and sound rules (v7, 18 Dec 2026) pass on the example and fail the three old episodes; a
fresh Sonnet reviewer failed ep 2 although every measured check passed. Reference mode and cut tables are untested
in Flow. No series has been produced with them yet; results and open gaps are in evals/prompts.md.
