# Writing and directing for the ear

## Contents
- The rules, most impact first
- Script prep checklist (before any generation)
- Rewrites: before and after
- Director's note (short form)
- Consistency across a long script
- Listening checklist for the human pass

Sources: Google Gemini speech-generation guide, ElevenLabs prompting guides, NPR/JEA broadcast writing, voice-over
script timers (all read 2026-10-08), plus our measured tests (marked "measured").

## The rules, most impact first
1. **Voice first.** Pick (or design) a voice whose natural read already fits; direction only nudges it.
   ElevenLabs: "The most important parameter ... is the voice you choose." Google: put persona in voice design.
2. **Short, constant style, or none.** 3-5 words ("warm, confident, conversational"). Google calls long director's
   notes the main cause of voice drift; our 8-take test found no naturalness gain from any style, so keep it short.
3. **Write for the ear.** Short sentences, one idea each, contractions, the key word last, read it aloud; "if it
   sounds like writing, rewrite it" (NPR via JEA).
4. **Spell out what machines misread:** numbers, dates, currencies, units, URLs, acronyms, brand names
   ("€249" → "two hundred forty-nine euros"; "desertmagic.ma" → "desert magic dot M A").
5. **Punctuation is direction.** Full stop = a breath and a reset; comma = a short hold; ellipsis = weight before
   a payoff; a one-word sentence lands hard ("On Telegram."). Gemini also takes `<short pause>`, `<breath>`.
6. **Emphasis by CAPS on one word per sentence at most** ("in ONE message"). More than that sounds like shouting.
7. **Generate paragraphs, not lines.** ElevenLabs advises 250+ characters (short prompts are inconsistent); our
   single takes of short lines scored lower too. Split afterwards with `split_lines.py`.
8. **Cut words instead of speeding up.** Aim 140-180 words a minute for explainers (about 2.3-3 words/s);
   measured Gemini default reads ran 160-205 wpm, too fast for some voices, so write 10% under and add pauses.
9. **Fix pronunciation explicitly.** Respell on Gemini ("Postiz" → "POST-iz"); IPA between slashes on ElevenLabs v4.
10. **Two takes, keep the clean one.** Measured with a stable scorer, takes of the same script and voice are nearly
    identical in naturalness; the second take is insurance against a misread word (2 of 65 takes had one).
    Naturalness comes from the voice choice (rule 1), not from more takes.
11. **Natural, not perfect:** a breath before a new idea, a slight pause before the payoff, one light disfluency
    in casual reads. Never in every sentence.
12. **Disclose AI voices where the platform or law requires it**; never imitate a real person.

## Script prep checklist (before any generation)
- [ ] Read aloud at target pace; every sentence ≤ 20 words, one idea.
- [ ] Numbers, dates, money, URLs, acronyms written as spoken.
- [ ] Brand and foreign names respelled or listed for the ear's hotwords.
- [ ] One CAPS word at most per sentence; ellipsis only before payoffs.
- [ ] Length: words ÷ 2.6 ≈ seconds (explainer pace); fits the slot with 10% to spare.
- [ ] No directions inside the text ("Say warmly:"), they belong in style.

## Rewrites: before and after
1. "Our platform, which leverages AI, enables clinics to reduce no-shows by 32%."
   → "Missed appointments cost you money. Our AI cuts them... by a THIRD."
2. "Book your Marrakech desert tour (3D/2N, from €249) today at desertmagic.ma."
   → "Three days. Two nights under the Sahara stars. From two hundred forty-nine euros. Book at desert magic dot M A."
3. "Most goals die in a notes app. Hermes Agent fixes that. You tell it your goal in one message, and it builds you a
   team of five helpers: a planner, a researcher, a scheduler, a memory, and a skill builder."
   → "Most goals die... in a notes app. <breath> Hermes Agent fixes that. You tell it your goal in ONE message, and
   it builds you a team of five helpers. <short pause> A planner. A researcher. A scheduler. A memory... and a skill
   builder." (measured over 8 takes: pace 180 → 160 wpm every time; naturalness the same)

## Director's note (short form)
Keep it in a notes file next to the jobs (jobs.json has strict keys); send only `style` and the voice to the model.
```
Listener: one busy founder scrolling LinkedIn      Voice: charon (or designed voice_...)
Style sent: "warm, confident, conversational"      Pace: ~160 wpm, slower before the payoff
Emphasis: ONE word per sentence max                Pronounce: Postiz = POST-iz
Avoid: announcer read, same pitch drop on every line, rushing lists
```

## Consistency across a long script
- One voice, one style string, one model for the whole project.
- Generate by paragraph (250-800 characters); keep paragraph boundaries where a new idea starts.
- Gemini: no request stitching; keep paragraphs self-contained. ElevenLabs: `previous_text`/`next_text` or
  request ids (not on eleven_v3).
- Re-generate a whole paragraph rather than patching one sentence into it (the join is audible).
- Same post chain and loudness for every file.

## Listening checklist for the human pass
Flat or sing-song pitch · same pace everywhere · stress on the wrong word · pitch dropping at the end of every
sentence · over-enunciation · breaths missing or too loud · joins between paragraphs · brand names · numbers ·
length vs slot · loudness. Listen once on phone speakers.
