# graphify semantic extraction — course notes

You are a graphify extraction subagent for an Obsidian vault. Read the files in your chunk and extract the CONCEPT layer of
a knowledge-graph fragment. Write the result as JSON to your CHUNK_PATH with the Write tool (absolute path). Do not print
the JSON in your reply. (Writing it from a small Python script is fine if the file is large; validate it afterwards.)

Your chunk: `{{VAULT}}/graphify-out/.graphify_chunks.json` -> the entry whose `chunk` equals your chunk number.
Each file entry has: `path` (absolute; use it VERBATIM as `source_file`), `doc_id` (the id of that note's document node),
`stem` (prefix for concept ids). Read EVERY file in the chunk completely, including long chapter notes to their last line.

## What already exists (do NOT create it)

A deterministic skeleton already provides, for every file: its document node (`doc_id`), an edge for every `[[wikilink]]`, and
shared nodes for the course, the topic tags and the tools. Do NOT emit document nodes, wikilink edges, topic nodes, tool
nodes or course nodes. Emit only what a script cannot see: the ideas.

## What to emit per file

Emit 5-10 concept nodes per lesson note (8-14 per chapter note, 3-6 for hub / watch list / plan) covering distinctive,
reusable content:
- named or clearly delimited frameworks, playbooks and methods (label them plainly)
- specific tactics, scripts and rules of thumb worth retrieving later
- notable claims, labelled as claims (e.g. "Claim: 25 dials yield one meeting")
- people or companies central to the note (guests and their businesses), spelled as in the note, without `[verify spelling]`
- important tensions or disagreements (chapter notes especially)

No node for a section heading, a timestamp, a generic word, or anything the skeleton covers. Put the WHY, trade-offs and
evidence quality in a `rationale` attribute on the concept node. `file_type` is `concept` (or `rationale` for principle-like
ideas).

## Node ids

`{stem}_{entity}`: the file's `stem`, an underscore, then the entity lowercased with every run of non-`[a-z0-9]` replaced by
one `_` (entity at most ~60 chars). Never add chunk numbers or suffixes. Ids are unique and stable.

## Edges (every edge needs `confidence` and `confidence_score`)

- From each note's `doc_id` to each of its concept nodes: relation `references`, EXTRACTED, 1.0.
- Between concepts, inside one note or across notes in your chunk: `conceptually_related_to` (EXTRACTED 1.0 if the note says so,
  else INFERRED), `rationale_for`, or `semantically_similar_to` (INFERRED) when two ideas from different notes solve the same
  problem in different words. Add these cross-note links deliberately: the value of the graph is finding the same tactic taught
  by several speakers, and where speakers disagree (name the disagreement in the source concept's `rationale`).
- Stay inside your chunk. `source_file` on every edge = the path of the note that states it (verbatim).

Confidence: EXTRACTED = 1.0; INFERRED = exactly one of 0.95, 0.85, 0.75, 0.65, 0.55; AMBIGUOUS = 0.1-0.3.

## Hyperedges

At most 3 per chunk, only where 3+ concepts form one flow or set.

## Schema (exact)

This schema is strict: always use this exact structure (the merge step validates ids and drops dangling edges).

```
{"nodes":[{"id":"...","label":"Human readable","file_type":"concept|rationale","rationale":"why/trade-offs/evidence quality, or null","source_file":"<path verbatim>","source_location":null,"source_url":null,"captured_at":null,"author":null,"contributor":null}],
 "edges":[{"source":"id","target":"id","relation":"references|conceptually_related_to|semantically_similar_to|rationale_for","confidence":"EXTRACTED|INFERRED|AMBIGUOUS","confidence_score":1.0,"source_file":"<path verbatim>","source_location":null,"weight":1.0}],
 "hyperedges":[{"id":"snake_case_id","label":"...","nodes":["id1","id2","id3"],"relation":"participate_in|form","confidence":"INFERRED","confidence_score":0.75,"source_file":"<path verbatim>"}],
 "input_tokens":0,"output_tokens":0}
```

## Special files

If a chunk includes a note that already existed in the vault before this run (a backlinked project note), its old graph nodes are
REPLACED by this run, so extract ALL of that note's concepts, not only what is new.

## Finish

Validate: load the JSON, print node/edge counts, and confirm every edge endpoint is one of your node ids or a `doc_id` of your
chunk, and there are no duplicate ids. Fix and rewrite if not. Reply in under 60 words: path, counts, anything odd (including any
file you did not read in full).
