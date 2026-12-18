# course.json format

## Contents
- Top level
- Lessons and blocks
- Text markup
- Drawing recipes
- Label limits
- Other languages

A working file that uses every recipe is `../examples/course.json`. Copy it and replace the content.

## Top level

| Field | Rule |
|---|---|
| `title` | Page name, 2 to 5 words |
| `slug` | File name, lowercase with hyphens |
| `lang` | `en` by default |
| `headline`, `highlight` | Big heading; `highlight` is the piece of it that gets the marker stroke |
| `lead` | The honest one-paragraph answer |
| `stats` | 2 to 4 of `{value, label, source, color}`. `source` is required: where and when it was read |
| `start` | `{title, moves: [{bold, text}]}`, 1 to 3 moves. Time and needs go in `text` |
| `lessons` | Aim for 5 to 7; the build accepts 3 to 8 |
| `quiz` | 3 to 8 of `{q, options, answer, why}`. `answer` counts from 0 |
| `sources` | `{intro, items: [..]}` |
| `ui` | Optional translations of the page's buttons and labels |

Colors everywhere: `white gray blue green yellow red violet`.

Icons: `person search robot page link star pin chart calendar check cross megaphone bulb flag warning
target send loop terminal lock database gear money clock`.

## Lessons and blocks

A lesson: `{nav, title, icon, color, minutes, lead, blocks}`. `nav` is 1 to 3 words. `minutes` is your reading-time
estimate (default 2). At least one block is a drawing.

Any block may add `heading` and `heading_icon`, shown above it.

| `type` | Fields |
|---|---|
| `diagram` | `diagram: {recipe, title, desc, ...}`, optional `caption` |
| `text` | `text`, optional `small: true` |
| `heading` | `text`, `icon` |
| `terms` | `items: [{term, meaning, color}]` for new words |
| `cards` | `items: [{title, icon, color, bullets or text}]` |
| `note` | `title`, `text`, `color`, `icon`. Red for a risk |
| `table` | `head: [..]`, `rows: [[..]]` |
| `checklist` | `items: [{bold, text, when}]`. Ticks are remembered in the reader's browser |
| `moves` | `items: [".."]`, a numbered routine |
| `copy` | `items: [{intro, text}]`, commands or prompts with a copy button |
| `linkbuilder` | `base` (https), `pages: [{label, path}]`, `channels: [{label, source, medium}]`, `campaign`, `note` |

## Text markup

Plain text, plus `**bold**`, `` `code` `` and `[label](https://...)` or `[label](#l3)`. HTML is shown as text.

## Drawing recipes

A node is `{title, text, color, icon, dashed}`. Every drawing needs `title` and a one-sentence `desc`.

| Recipe | Use when the reader must see | Fields |
|---|---|---|
| `steps` | a path in order | `items`: 2 to 8 nodes |
| `doors` | two routes from one start to one end | `start`, `end`, `lanes` (exactly 2): `{first, second, caption, color}` |
| `map` | who reads or feeds whom | `headers` (3), `source`, `rows` 2 to 6: `{middle, right, dashed}` |
| `layers` | what rests on what | `layers` 2 to 4, top first: `{title, text, status, color}`; `callout` points at the top layer; `footnote` |
| `bars` | shares of a total | `rows` 2 to 7: `{label, value, max, color, text}`; `footnote` |
| `columns` | change in size | `groups` 1 or 2: `{title, color, bars: [{label, value, text}]}` |
| `decision` | yes or no choices | `start`, `questions` 2 to 4: `{ask, pass: "yes"/"no", exit: {title, text, good}}`, `final`, `aside` |
| `merge` | several inputs, one hub, one result | `inputs` 2 to 4, `hub`, `result`, `footnote` |
| `fan` | one thing becomes many, then one outcome | `source`, `items` 2 to 5, `result` |
| `loop` | a repeating cycle | `steps` 3 to 6, `center` |
| `custom` | nothing above fits | `height`, `boxes` (`x, y, w, h, title, text, color, shape, icon`), `arrows: [{points, dashed}]`, `texts`. Canvas is 880 wide; arrows use right angles |

In `map`, `dashed: true` marks a link that is reported but not confirmed. Say so in the caption.

## Label limits

The build stops when a label cannot fit and names it. Safe sizes: a box title up to 18 characters,
a second line up to 24, a diamond question up to 14, a bar label up to 30. Move detail into the
caption, cards or a table.

## Other languages

French and other Latin-script languages work: set `lang` and translate `ui` using these keys
(keep the `{n}` style placeholders): `kicker lesson mark done progress start copy copied selected correct
retry quiz_meta quiz_title swipe nav page channel campaign yes no`. `yes` and `no` are the words printed on
`decision` arrows; `pass` in the course file stays `"yes"` or `"no"` in every language.

Arabic and Darija are not supported: the fonts and left-to-right drawings are wrong for them.
Say so and ask how to proceed.
