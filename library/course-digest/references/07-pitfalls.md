# Pitfalls and fixes (all hit during the first run)

Read this list before starting; each line cost time once.

## Access and scraping
| Symptom | Cause | Fix |
|---|---|---|
| Classroom redirects to `/about`, LOG IN visible | pane not signed in; the user logged in in normal Chrome | user logs in inside the Browser pane (it may be hidden); or use Claude-in-Chrome if connected |
| `cookies.json` is `{}` | Skool's auth cookie is not JS-readable | scrape from inside the pane (`scripts/pane/`) |
| No way to get data out of the page | CSP blocks fetch to localhost, `navigator.clipboard` denied | button + `execCommand('copy')`, then `Get-Clipboard -Raw` |
| Course-level payload has 1 lesson body | Skool only fills one `desc` per course payload | per-lesson `?md=` fetch (built into the script) |
| A "locked" course | `privacy` 1 = paid tier, 2 = restricted | record, report, do not fetch |

## Transcripts and inputs
| Symptom | Cause | Fix |
|---|---|---|
| Word totals ~2x too high | counted the timestamped copy too | count only the `## Transcript` block |
| `UnicodeEncodeError` printing lesson text | cp1252 console | `PYTHONIOENCODING=utf-8` (scripts call `reconfigure`) |
| System Python has no yt-dlp | packages live in another environment | point `$YTDLP_PY` at it; `env -u PYTHONPATH <python>` |
| Heredoc `python -` hangs | falls through to an interactive interpreter | write a .py file and run it |
| One group is far larger than the others | greedy grouping of a course with long episodes | split in `groups.json`, re-render briefs |
| Loom/Drive/Mux lessons have no transcript | only YouTube is automatic | drop `.vtt/.srt/.txt` in `_external/NNN.*` and re-run `fetch_captions.py`; otherwise they show as MISSING, skipped in the ledger and NOT ANALYSED in the guide |
| Validator fails after a lesson was skipped | expected lesson range no longer contiguous | validators read `groups.json`, not first/last arguments |
| Note validator forces padding on a 6-minute clip | fixed minimums | minimums scale with video length (short clip: 40-word summary, 2 ideas, 1 action) |
| `stages._help` appears as an analyst tag | template help key | keys starting `_` are stripped when the config loads |

## Analysis
| Symptom | Cause | Fix |
|---|---|---|
| Theme slices of 100k+ words | broad stage tags (mindset, scaling) tag most lessons | flat `atoms.md` + grep-and-read agents |
| Agent numbers not in the transcript | title/description marketing, arithmetic, hallucination | `spot_check.py`, grep headline figures, treat titles as claims |
| Agent read only the start of long files | context pressure | require full reads; ask agents to report anything unread; re-dispatch |
| Partial `gNN_xx.json` files picked up | loose glob | scripts glob `g[0-9][0-9].json` only |
| Almost everything is `optional` | interviews are talking heads | correct: keep `must` for live calls, screen-share builds, delivery |
| Contradictory offers/prices across lessons | the creator changes the offer between episodes | report as decision points and caveats, never pick silently |

## Guide, vault, graph
| Symptom | Cause | Fix |
|---|---|---|
| Watch cards entirely red | `.v-must` used for both badge and card | scoped `.badge.v-must` |
| Preview shows the old page | Browser pane cache | append `?v=N` |
| `file://` refused | pane policy | serve via http.server + `.claude/launch.json` in the project root |
| Progress bar shows 545 tasks | counted every lesson checkbox | count only `s-`/`plan-` keys |
| Wikilink unresolved | note name has characters Obsidian rejects | `safe_name()` strips `\/:*?"<>|#^[]` |
| Graph update pulls in unrelated notes | `detect_incremental` lists all changes | restrict `.graphify_detect.json` to the project; other files stay unstamped |
| Community names wrong after re-run | clustering is not deterministic | anchor names on concept labels, not ids |
| One new note re-labelled ~940 existing nodes | `cluster` re-clusters the whole graph | for small updates run `graph_update.py place` (keeps every existing community) |
| `rm -rf` / inline unlink blocked | dcg guard | do not delete; overwrite files; run helper scripts as files |

## Judgement
- Never present a course's income or client claims as fact; keep the hype list and the "who profits" caveat.
- A digest of someone else's paid or gated course is for the user's personal study: keep files local, keep notes paraphrased,
  keep short quotes (<15 words), do not publish or share without being asked.
- The personal plan is an adaptation, labelled as such, using only the user's own numbers.
- Say what was not covered (locked lessons, on-screen-only content, caption errors) in the guide and in your report.

## Non-English course (YouTube + Loom)
| Symptom | Cause | Fix |
|---|---|---|
| `make_agent_inputs.py` FileNotFoundError `.en.json3` | captions fetched with `--lang ar-orig` | fixed: it now globs `<videoId>.*.json3` |
| Non-English course | YouTube auto track is `ar-orig` (Arabic original) etc. | `yt-dlp --list-subs` one video, then `fetch_captions.py --lang <code>`; tell analysts to write notes in English |
| Loom lessons: "no caption track" | Loom does not transcribe Darija; its GraphQL `FetchVideoTranscript` returns null URLs | Whisper locally (slow on CPU) or report as NOT ANALYSED |
| One course of 39 lessons, 2 videos | creator reuses one Loom across "Day N" lessons | count unique video links before quoting hours |
| Synthesis refs to lessons without notes were dead links | chapters cite text-only/Loom lessons | fixed: coverage-table rows carry the `L###` anchor for lessons without notes |
| dcg blocked a command with `$PY $S/...` variables | parsed as a variable executable | write literal interpreter and script paths |

## A hand-written course into the vault and graph
| Symptom | Cause | Fix |
|---|---|---|
| `merge` says "Replaced N node(s)" (hundreds) and edges drop | `.graphify_chunk_ao_N.json` files from an earlier course are still in `graphify-out` and the merge globs them | rename them to `.graphify_stale_ao_N.json` before `merge`; the pitfall above about `chunk_*` globs does not cover a leftover `chunk_ao_*` |
| `prep` cannot run: no analyst notes or lesson index | the course was written by hand | use a deterministic builder that reads the template headings (outcome, framework, rules, mistakes, deliverable): write a small builder script of your own; it writes `chunk_00`, one `chunk_ao_1`, `chunks.json` and `uncached.txt` |
| `place` lumps all new nodes into one community and crashes on unnamed nodes | Many existing nodes have a community but no name | own placement into fresh community ids (verify nothing old changed) |
| Hundreds of existing nodes show a new community name after `to_json` | the exporter labels by community id and the old graph has several names per id | restore each old node's own `community_name` after writing; diff old against new |

## Local folder of MP4s
| Symptom | Cause | Fix |
|---|---|---|
| Hundreds of video and timestamp links in the guide did nothing | `local_intake.py` stores `local://<path>`, which browsers cannot open, and timestamps were only added to YouTube links | fixed in `build_guide.py`: local links become a path relative to the guide plus `#t=<seconds>`; it warns about missing files. Project not at `<course>/_digest`: set `source.root` in the config |
| Video links 404 in the Browser pane preview | `http.server --directory _digest` cannot serve `../` | serve the course folder (`--directory .`) and open `/_digest/<guide>.html` |
