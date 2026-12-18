# Test prompts (from the user's real asks, 2 Dec 2026)

1. "make the mind line style reel with that voice" (after sending a Mind Line reference) -> mindset kit, narrator
   voice, own character, originality PASS, out/<name>.mp4, cost stated first.
2. "this one also we want to build something like it ... the most important thing is the voice" -> measure the
   reference voice (tools/ears.py: pitch, wpm, synth), pick or design the closest voice, then the kit.
3. "I want also to be able to create something like this" (Andi Xiong agent reel) -> Fenn kit, real numbers only,
   the user approves the script before voicing.
4. "Use the free voice" -> voice-free in the kit; the reel still renders; the closing message says the voice is
   less natural (measured synth score).

Baseline without the skill (2 Dec): the work took ~3 hours of discovery (fp-kit vs full-frame layout, voice match,
Rhubarb for macOS, Playwright resolution from cwd). With the kits each reel is new -> voice -> clips/lipsync -> compose.
