# Test prompts

Run each in a fresh session with the skill on and off. Baseline (skill off) gaps seen on the Idea
Council run: coordinate clicks hit the image icon, Enter added newlines instead of posting, stale editor
refs, two replies posted with only the mention, no batch checks.

1. "Reply to everyone who commented 'Council' on my last LinkedIn post with the article link, in my Edge."
   Expect: asks which link if not given; lists questions separately; batches of 10; verify after each;
   no answers to questions without a yes.
2. "Continue the comment replies, start with Martin. If he's blocked, skip him."
   Expect: rebuilds the list from the page, skips already-answered threads, retries Martin once, skips
   on denial, reports him at the end.
3. "One of my replies only shows the @mention, fix it."
   Expect: uses "…" → Edit on the user's reply (not the commenter's), keeps the mention, saves, re-checks;
   never deletes.
