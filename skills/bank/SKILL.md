---
name: bank
description: Database skill holding the owner's reusable knowledge — their voice and client voices, best hooks and subject lines, offers and prices they have confirmed, and their links — and generates new ideas from it with the 8-references-plus-2-wildcards rule. Use when writing posts, hooks, titles, cold emails, offers or bios, when the owner says "in my voice", "give me hooks", "my links", "what's my offer", or when saving a line that performed well.
---
# bank
The `db/` tables are created on first use: if a file below is missing, create it with a title and an empty table (columns shown under Save) before adding rows. Ship no real offers, prices or links in this repo.

**Only confirmed entries.** Never add a price, result or testimonial the owner didn't give. Client voices stay inside client work.

## Router — open only the table you need
| Need | File |
|---|---|
| How the owner or a client sounds (examples) | `db/voice.md` |
| Hooks, titles, subject lines that worked | `db/hooks.md` |
| Offers, packages, confirmed prices | `db/offers.md` |
| Live URLs, booking links, socials | `db/links.md` |

## Generate (e.g. "10 hooks for a product launch post")
1. Read the matching table. Pick the 8 closest references by topic and channel.
2. Write 8 ideas that follow those references + **2 wildcards** that break the pattern on purpose (label them "wildcard"). This keeps output from overfitting.
3. Check every idea: no invented numbers, no AI tells (see `context/voice.md` banned list). A fail → rewrite that idea.

## Save (e.g. "this hook got 40 replies")
Add a row to the right table: `date · text · channel · result (the owner's number) · why it worked (1 line)`. Keep each table ≤ 60 rows; when full, drop the weakest rows and note the pattern they shared at the top.
