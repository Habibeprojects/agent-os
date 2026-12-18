# Lens: technical

**For:** programming books, AI and automation manuals (agents, prompting, n8n, LLM apps),
engineering texts, methods and practitioner handbooks, marketing or SEO books that are mostly
procedure. Books whose content is procedures, code, and design choices.

The lens never claims code was executed. booklens does not run code.

## Handling the source

- **Never claim code runs.** Do not write "runs", "tested", "verified", or a version string as
  if checked. The chapter gate fails on "Tested against" anywhere in a book folder, and the
  finish gate fails on it across the folder.
- **Code goes in fenced blocks, trimmed to the point.** Fenced code does not count toward the
  length ratio, so carry what a reader needs to follow the procedure. Four lines that show the
  idea beat the full listing.
- **Prompts and templates are code.** A prompt the author gives goes in a fenced block, verbatim,
  labelled as the author's prompt.
- **Versions are recorded as the book states them.** "The author uses NumPy 1.7" is digest.
  Whether that is current is outside this folder. AI books date fast; the `edition` field in
  `_source/manifest.json` records when the book was published so a reader can weigh that.
- **Procedures keep their order.** Numbered steps stay numbered, in the book's sequence.
- **Equations and circuits** follow the science lens rules: fenced LaTeX, symbols defined as
  the author defines them.

## decisions.md

This lens requires `decisions.md`, from `assets/decisions-template.md`. Append after every chapter:
each when-to-use-what choice the book offers, with the condition the book attaches. If the book
states a preference with no condition, write `no condition given`. The finish gate fails without
the file.

## drill.yaml items

Include at least one item per chapter on a **failure mode** the book warns about, quizzing the
cause the author names.
