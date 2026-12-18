# Lens: science

**For:** science, theory, philosophy, history, psychology, economics, social science,
textbooks, and AI books that argue from research rather than teach a tool. Books built as an
argument about the world across many chapters.

The lens records what is on the page. It keeps no evidence ledger and never grades a claim's
support; that is evaluation and it lives outside this folder.

## Handling the source

- **Report method details the author reports.** Study design, sample size, effect size,
  population, year, when the book gives them. "The author reports a twin study of 1,200 pairs"
  is digest. Leave out any detail the book does not give. Do not supply it from memory.
- **Carry scope conditions forward.** When the author limits a claim to a population, regime,
  or timescale, that limit goes in the same bullet as the claim. A claim separated from its
  stated condition misrepresents the book.
- **Equations go in fenced blocks.** Use LaTeX inside a fenced block so they are excluded from
  the length ratio, and state in prose what each symbol means as the author defines it.
- **Figures become one line.** Say what the figure shows, as the author describes it.

## argument.md

This lens requires `argument.md`, from `assets/argument-template.md`. Append after every chapter:
the premises the author states, what the author offers in support of each, the dependencies the
author draws, and what the author promises to establish later. The finish gate fails without it.

## drill.yaml items

Include at least one item per chapter on a **scope condition** the author states. The common
failure with science books is remembering the conclusion and losing its condition.
