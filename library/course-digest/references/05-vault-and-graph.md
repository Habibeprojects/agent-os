# Phases 8-9: Obsidian vault and graphify graph

## Contents
1. Vault export
2. Graph update recipe
3. Verification queries
4. Pitfalls specific to graph updates

## 1. Vault export

`export_to_vault.py --project DIR [--dry-run]` writes, under `vault.folder`:
hub note (map of content), watch-list note, one chapter note per synthesis theme, one note per lesson
(`<prefix> Lnnn - <title>`), and (when `plan.json` exists) a project note in `vault.projects`. Notes use the vault's
conventions: frontmatter `type/status/tags/created`, `[[wikilinks]]`, unique note names. Chapter notes link to every supporting
lesson and lesson notes link back to their chapters, the hub and the watch list: that is what makes the graph useful.

- Fill `vault.related` with existing notes the hub should link to (only ones that exist are used) and `vault.backlinks` with
  existing notes that should gain a `## Related` bullet pointing at the hub and plan (idempotent).
- Run `--dry-run` first: it reports counts and unresolved wikilinks (must be 0). It never touches anything else in the vault.
- Your vault: `$VAULT` in SKILL.md (write it expanded in `vault.root`) (PARA: `30 Resources` for course material, `10 Projects` for plans).
  Book digests use `30 Resources/Book Notes`; do not put course notes there.
- Add a `10 Projects/<Name> Skill.md` note when a skill is created (the convention: Location / Decision / Related).

## 2. Graph update recipe (incremental, project notes only)

Prerequisite: `<vault>/graphify-out/graph.json` exists (build it once with `/graphify`). The interpreter with graphify is in
`<vault>/graphify-out/.graphify_python` (Windows: system Python 3.13 / `py -m graphify`; macOS: `uvx --from graphifyy python` and `uvx --from graphifyy graphify`; elsewhere install with `python -m pip install graphifyy`). Work from the vault directory.
Write helper code as .py files (the dcg guard blocks inline `python -c` unlink/`rm -rf` cleanups) and leave the `.graphify_*`
sidecars in place.

```
cd <vault>
G=<graphify python>; U=~/.claude/skills/course-digest/scripts/graph_update.py
$G $U detect  --project DIR     # what changed; counts this project's notes vs unrelated changes
$G $U prep    --project DIR     # restricts detection to this project, backs up graph.json, writes the skeleton and chunk lists
```
`prep` writes `.graphify_chunk_00.json`, the deterministic skeleton: a document node per note (`{path_stem}_document`), a `references`
edge per resolvable wikilink (targets in existing notes reuse their existing document node ids), and shared nodes for the course,
each topic tag and every tool named in 2+ lessons. Then dispatch one agent per chunk in `.graphify_chunks.json` (~19 lesson notes
each, plus one chunk for hub/chapters/plan/backlinked note): render `graph_agent_spec.md` (`init_project.py --briefs`) and use

> Read `<DIR>/graph_agent_spec.md` and follow it exactly. Your chunk number is N of M. CHUNK_PATH = `<vault>/graphify-out/.graphify_chunk_ao_N.json`

(`ao` is a fixed marker the merge step globs; it is not the course prefix). Agents may build the JSON with a script; that is fine.
When all chunks exist:

```
$G $U merge   --project DIR     # validates ids, drops dangling edges, caches, build_merge into graph.json
$G $U cluster --project DIR     # cluster, carry existing community names, name new ones, write graph.json + GRAPH_REPORT.md
py -m graphify export html      # from the vault; regenerates graph.html
$G $U finish  --project DIR     # save manifest; other changed notes stay queued
```
Community naming: existing community names are carried over by majority vote. New communities that centre on one lesson are named
after it; the hub's community is "<Title> Course Hub and Topics"; anything else uses `.graphify_labels_manual.json`
(`{"anchor concept label substring": "Plain name"}`, keyed by a concept so it survives re-numbering) or a fallback name that the
script prints. Clustering is not deterministic between runs, so never key names by community id.

### Small updates (one or a few notes, e.g. a new `10 Projects/<Name> Skill.md` note)

`prep` and the chunk agents are built for a whole course. For a handful of notes, skip the agents: write the chunk yourself as
`.graphify_chunk_one.json` (the note's document node id `{path_stem}_document`, 8-10 concept nodes with a `rationale`, `references`
edges from the document to its concepts and to the existing document nodes its `[[wikilinks]]` resolve to, plus a few
`conceptually_related_to` edges into existing concepts), merge it with `build_merge` (same as `merge`), then run
`graph_update.py place` instead of `cluster`, then `py -m graphify export html` and `finish`.

`place` keeps every existing community and name and only puts the new nodes where most of their existing neighbours live.
Never use `cluster` for a small update: a full re-cluster is not deterministic and on a one-note update it renamed 941 existing
nodes (duplicate names get numeric suffixes like "First Client Challenge Rules (21)"). Wikilink targets that are not in the graph
yet (notes still queued for a later update) are skipped; they gain their edges when those notes are extracted.

## 3. Verification queries

From the vault: `py -m graphify query "<a question the course answers>" --budget 500`. A good sign: the answer nodes come from
the lesson notes of the right lessons (with their community names) and connect to older notes in the vault. Also query the
hub and plan (`Which communities hold the <title> hub and the plan?`). Report node/edge/community counts before and after.

## 4. Pitfalls specific to graph updates

- `detect_incremental` reports every changed vault file, not only yours. Restricting the detect file to your notes keeps the rest
  unstamped for a later update; saving the manifest from the unrestricted list would mark them done and lose them.
- Re-extracting a pre-existing note (a backlinked project note) replaces its old graph nodes, so its chunk agent must extract the
  whole note.
- Stale `.graphify_chunk_NN.json` files from earlier runs match a naive `chunk_*` glob; the merge reads only `chunk_00` and `chunk_ao_*`.
- The shrink guard refuses to overwrite a bigger graph.json. If it trips, the update lost nodes: investigate, do not force.
- Agents can under-read long chapter notes; require "read every file completely" and ask them to report anything not read in full.
- graph.json can exceed 4 MB; that is normal.
