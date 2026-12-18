# course.config.json

One file per course project, at the root of the project directory (`--project DIR`). Every script reads it.
Only `slug` and `title` are needed for Phases 1-2 (scrape, transcripts, agent inputs). Design `stages` and `themes` after you have
seen the lesson titles and before Phase 4: every later script asks for them and says so if they are missing.
Start from `assets/course.config.template.json`; `assets/example.course.config.json` is a fictional worked example of the config shape. Keys starting with `_` are ignored.

| Key | Required | Meaning |
|---|---|---|
| `slug` | yes | short id, used for default file names and graph prefixes |
| `title` | yes | course name as the user says it ("Agency Owners"); appears in the HTML, vault notes and topic node labels |
| `topic` | no | one phrase describing the subject, written into the analyst briefs |
| `source.label` | no | frontmatter `source:` of vault notes |
| `source.root` | local courses, if the project is not `<course>/_digest` | course folder that `local://` video paths start from, relative to the project. Default: the project's parent. `build_guide.py` turns each `local://` link into a path relative to the guide plus `#t=<seconds>`, and warns about videos it cannot find |
| `stages` | yes | `{slug: label}` topic tags analysts may use. Design 12-25 tags for THIS course: each stage of the journey it teaches, plus `mindset` and `other`. Validators reject tags not listed. They drive HTML filters, topic nodes in the graph and the theme mapping |
| `themes[]` | yes | synthesis chapters: `id` (`T0`,`T1`...), `chapterName` (vault note name), `stages` (tags this chapter owns), `lessons` (explicit lesson numbers, for a spine chapter), `scope`, `keywords` (prompt hints for the synthesis agent) |
| `guide.output` | no | output HTML file name (default `<slug>-digest.html`) |
| `guide.generated` | no | date string shown in the guide (default today) |
| `guide.eyebrow`, `guide.heading` | no | hero copy (defaults derived from `title` and total hours) |
| `guide.caveat` | strongly | who profits from the course and why its numbers are unverified; shown in the Caveats section |
| `guide.source` | no | one-sentence source statement in the Coverage section |
| `vault.root` | for vault/graph | absolute path of the Obsidian vault |
| `vault.folder` | for vault/graph | vault-relative folder that holds the course notes (must be unique to this course: the graph update treats everything under it as this project) |
| `vault.projects` | no | folder for the plan note (default `10 Projects`) |
| `vault.lessonPrefix` | no | short prefix in lesson note names: `AO L001 - Title` |
| `vault.hubName`, `vault.watchName`, `vault.chapterPrefix`, `vault.planNote` | no | note names; defaults derive from `title`; omit `planNote` to skip the plan note |
| `vault.tags` | no | tags on every note |
| `vault.related` | no | existing note names the hub and plan link to (missing ones are ignored) |
| `vault.backlinks` | no | existing notes (vault-relative paths) that get a `## Related` bullet to the hub/plan |
| `vault.graphPrefix` | no | id prefix for shared graph nodes (default `slug`) |

Chapter membership: a lesson belongs to a theme when its number is in `themes[].lessons` or any of its `stages` is in
`themes[].stages`. Give every stage tag to at least one theme, otherwise lessons tagged only with it get no chapter link.

Files the pipeline creates in the project directory: `_payload.json`, `lessons.json`, `locked.json`, `_captions_raw/`,
`transcripts/`, `transcripts_manifest.json`, `agent_input/`, `lesson_index.json`, `groups.json`, `notes/gNN.json`, `atoms.md`,
`synthesis/T*.json`, `plan.json` (optional), `build/` (Gate 1 ledger), the three rendered briefs, and the guide HTML.
