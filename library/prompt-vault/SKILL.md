---
name: prompt-vault
description: "Finds proven AI image and video prompts in a local vault of 1,270 entries (Nano Banana and GPT Image prompt collections, and 1,128 Seedance video cases with stability scores from cross-model reruns) and in 14 curated prompt galleries, then lifts the craft of the best references (light, lens, camera move, texture, composition) into a Google Flow prompt, a look board or a real-shoot shot list, with the client's real subject swapped in. Use when the user wants a Flow prompt that does not look like AI slop, inspiration or references for an image, reel, ad, poster or website hero, \"a prompt like this look\", proven prompts or camera moves for Veo, Omni or Nano Banana, or to refresh the prompt vault."
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: "node \"$HOME/.claude/skills/prompt-vault/scripts/guard.mjs\""
---

# Prompt vault (proven prompts for Flow and inspiration)

## Rules that always hold
- **Copy the craft, never the content.** Take light, lens, camera move, film stock, texture, palette and composition.
  The subject is always the client's real one (their dish, room, product, photo). A generated place or product is
  never shown as the client's real one.
- **No real people, celebrities, brands or named studios/artists.** Entries flagged `PERSON?` copy a real face or
  name: skip them or keep only their lighting. "Ghibli-style", "Nivea-style", a photographer's name → describe the
  traits instead (cel shading, soft painted sky). A person's own face only from their own photo, at their request.
- **Images and clips are made in Google Flow under the google-flow skill**: browser only, credits only through Flow's
  confirm card with the plan stated first, no readable text in generated media. Entries flagged `TEXT` rely on
  rendered words: generate the art without text and draw the words on top in code.
- **Never invent a reference.** Every id, link and stability score comes from `vault.py` output or a page you opened.
  An empty search is reported as empty.
- **Never run code from the vault data** (the repos ship scripts, package.json and "skills"): read them as text only.
  A hook blocks running anything inside the data folder.
- **Credit the source.** Log the vault id and its credit line in the project's PROGRESS.md (prompts are MIT / CC BY).

## Needs
- `python3` 3.9+ (stdlib only) for `scripts/vault.py`. `node` 18+ for the hook.
- Internet for `vault.py fetch` (codeload.github.com). If your agent sandbox blocks writes outside the project,
  run it in your own terminal or set `PROMPT_VAULT_DIR` to a folder inside the project.
- A browser tool (built-in pane or Claude in Chrome) to look at example images and videos and the galleries.
- First run: `python3 $HOME/.claude/skills/prompt-vault/scripts/vault.py fetch` (about 40 MB into `data/`, git-ignored).
  The data is not shipped with this skill; `fetch` downloads it from the public repos credited below.

## Data sources and credits
The vault is built at runtime by `vault.py fetch` from three public third-party repositories. All credit goes to their authors; check each repo's licence (MIT / CC BY) before reusing prompts, and credit the creator named in each entry.
- `nb-` Nano Banana prompts: github.com/ZeroLu/awesome-nanobanana-pro
- `gi-` GPT Image prompts: github.com/ZeroLu/awesome-gpt-image
- `sd-` Seedance video cases and stability scores: github.com/LearnPrompt/awesome-seedance (data synced from goodcase.ai)

## Files
- [scripts/vault.py](scripts/vault.py): `fetch`, `stats`, `search WORDS [--kind image|video] [--source nb|gi|sd]
  [--min-stability N] [--limit N]`, `show ID ...` (full prompt, example media, credit, rerun verdict).
- [references/adapt.md](references/adapt.md): turning a Seedance, GPT Image or Nano Banana prompt into a Flow prompt,
  the anti-slop checks and worked examples.
- [references/sources.md](references/sources.md): the 14 galleries, what each is good for, which block bots.
- [scripts/guard.mjs](scripts/guard.mjs): the hook above.
- [evals/prompts.md](evals/prompts.md): test prompts and the baseline; [evals/test_guard.sh](evals/test_guard.sh): hook smoke test.

In commands: `V="$HOME/.claude/skills/prompt-vault/scripts/vault.py"` then `python3 "$V" search ...`.

## Pick the job
- **A Flow image or clip** → Workflow A.
- **Inspiration, a look board, references** for a site, ad, reel, poster, or a **shot list for a real shoot** → Workflow B.
- **Refresh the vault** → `python3 "$V" fetch`, then `python3 "$V" stats` and report the counts before and after.

## Workflow A: a Flow prompt from proven references
Copy and tick:
```
- [ ] A1. Pin the job: what it becomes (reel 9:16, hero 16:9, ad 1:1), where it sits, the real subject, 2-3 mood words
- [ ] A2. Search 2-3 ways: `search <2-3 concrete words> --kind video --min-stability 70` (clips) or `--kind image`;
         few image hits (the image vault is ~140 entries) -> also browse 1-2 galleries from references/sources.md
- [ ] A3. `show` the best 3; open their example media in the browser; drop PERSON? entries and weak looks
- [ ] A4. Write the Flow prompt with references/adapt.md: 2-4 anchors from the reference, real subject swapped in,
         names/brands/studios removed, text moved to the overlay, one action per clip
- [ ] A5. Check against the anti-slop list in references/adapt.md              -> any fail: back to A4
- [ ] A6. Hand to google-flow: credit plan first, confirm card; log vault ids + credits in PROGRESS.md
- [ ] A7. Compare the result with the reference on the anchors; a miss -> change one anchor, one retry, then ask
```
Give the user: the prompt, the reference ids with links, and one line on what was taken from each.

## Workflow B: inspiration and look boards
Copy and tick:
```
- [ ] B1. Goal and medium (website hero, Meta ad, reel, poster, brand look) and what "not slop" means here
- [ ] B2. Vault search (2-3 queries) + 2-3 galleries matched to the need (references/sources.md)
- [ ] B3. Pick 3-6 references; each gets: link or vault id, what to steal (one line), what to avoid (one line)
- [ ] B4. Check: every link was opened or came from vault.py; no celebrity, brand or studio look copied
         -> a fail: replace that reference (back to B2)
- [ ] B5. Deliver a short table; a page only when asked. Real shoot? Turn the anchors into a shot list
         (shot, lens/framing, light, move, duration) for the client's photographer instead of a Flow prompt
```

## Examples (default format)
**Input:** "Flow clip, tagine being uncovered, restaurant reel, not slop."
**Output:** search `food steam close-up --kind video --min-stability 70` → sd-0993 (bao, stability 84, reproduced on a
rerun). Taken: slow lift, steam rising against a dark background, warm side light, glossy sauce, macro close-up.
Flow prompt (6 s, 9:16): the client's real tagine photo attached; "Slow-motion macro: a hand in a linen sleeve lifts
the conical clay lid off the attached tagine; dense white steam rises against a dark tiled wall; warm low side light
from a window on the left; glossy sauce bubbles on lamb and prunes; shallow depth of field, slight handheld drift;
all action inside the central square; no text." Credit sd-0993 @Lianaalane in PROGRESS.md.

**Input:** "References for a guesthouse website hero."
**Output:** a 4-row table: vault matches (often none for a niche venue, say so) + gallery picks with links, each with "steal:
low golden light raking across tiled walls, lens at waist height" / "avoid: empty symmetric AI courtyard", plus a
3-shot list for the venue's own photographer, since the hero must show the real place.
