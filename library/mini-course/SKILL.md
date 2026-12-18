---
name: mini-course
description: Builds a short, beautiful visual course as one web page with hand-drawn Excalidraw-style diagrams, icons, score tiles, lessons, checklists, copy-ready commands, a quiz and sources, plus editable .excalidraw files, from a project's real files or any topic. Use when the user asks for a mini course, a visual explainer or onboarding page, "explain how this works and how I use it", "teach me this strategy", "a course like the SEO one", or "make it beautiful with Excalidraw and diagrams", even without saying course. Not for writing video lesson scripts or lead magnets from other people's material (course-script-builder), digesting someone else's course (course-digest), or a single standalone diagram (diagram-design).
---

# Mini course

**Approval gate:** a private artifact is fine. Sharing it, committing, pushing, deploying, posting or sending needs the user's yes.

Turns what is true about a subject into a 10 to 20 minute course that ends in actions.
One JSON file goes in; a script draws the diagrams and builds the page.

## Rules that must hold

1. **Real facts only.** Every number has a source and a date. Never invent a value, result, price or quote to fill a tile or a drawing. Mark unknowns `[GAP: ...]` and report them.
2. **No secrets, patient data or paid course text** in the course file or the page.
3. **Use the scripts.** Write `course.json`; do not hand-write the page or place boxes by hand unless no recipe fits.
4. **Finished means checked:** the build lists no fault and `courseCheck()` returns `ok: true` at desktop and phone width.

Needs: `python3` (standard library only) and a browser for the check. The page loads two fonts from Google Fonts.

## Steps

Copy this checklist and tick it:

```
- [ ] 1 Facts   - [ ] 2 Plan   - [ ] 3 Write   - [ ] 4 Build
- [ ] 5 Browser check   - [ ] 6 Fact pass   - [ ] 7 Deliver
```

### 1. Facts
Read the project's own reports, data and decisions (or research the topic from primary sources). Keep a list: claim, value, source, date. Note the risks, deadlines and the uncomfortable truth. Done when every number you plan to show is on the list.

### 2. Plan
Read `references/writing.md`. Decide the reader, the one question the course answers, 5 to 7 lessons, and one drawing per lesson. Say the plan in one or two lines and carry on unless the user is choosing. If a lesson has no fact behind it, go back to step 1 or drop the lesson.

### 3. Write
Read `references/course-format.md` and copy `examples/course.json`. Put the new file in the output folder (default: `docs/mini-course/<slug>/` inside the project, otherwise `mini-course/<slug>/`). Replace every example word.

### 4. Build
Run from any folder, with SKILL_DIR set to this skill's folder:

```
python3 SKILL_DIR/scripts/build.py OUT/course.json --out OUT --fragment SCRATCH/<slug>.html
```

SCRATCH is a temporary folder for the publishing copy. The build lists every fault by lesson and block. Fix the JSON and run again (shorten labels; do not edit the output). If the same drawing keeps failing, choose another recipe.

### 5. Browser check
Open `OUT/<slug>.html` in a browser (keep it inside the project so page tools work). Then:

1. Run `await courseCheck()` in the page at about 960 px and again at 390 px.
2. Look at every drawing once. Arrows must end on the right box, and no label may crowd another.
3. Look once in dark mode: set `data-theme="dark"` on the root element.

If anything fails, go back to step 3.

### 6. Fact pass
Compare each number, date, name and command on the page with the list from step 1. Run each command shown, with a dry run where it would change something. If a command is denied or cannot run here, do not work around it: mark it "not tested" beside the command in the course and report it. If something differs, go back to step 3.

### 7. Deliver
- With the Artifact tool: publish the fragment privately (icon `book`), and give the link.
- Give the path of the page and of `diagrams/`.
- Report in a few lines: the 1 to 3 actions from "Start here", the open gaps, and what was not checked (the `.excalidraw` files are untested unless opened in Excalidraw).
- Save a memory note with the folder and link.

## Updating a course
Edit the same `course.json`, change the dates beside changed numbers, rebuild, repeat steps 5 and 6, and publish the same file path or link.

## If something differs
- No browser available: build, say the layout is unverified, and do not call it finished.
- No project files (a general topic): cite primary sources in `sources`; use `bars` and `columns` only with sourced numbers.
- Arabic or Darija: not supported yet (see `references/course-format.md`); say so first.
