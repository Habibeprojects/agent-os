# ElevenLabs (second provider)

Use it when the user wants a specific ElevenLabs voice or a cloned voice they own. Generation itself is done by
the `explainer-video` skill's `eleven_tts.mjs` (API key) or the ElevenLabs connector; this file is how to direct it.
Read 2026-10-08 from elevenlabs.io/docs/best-practices.

- **Licence:** free-plan output (voice and sound effects) is non-commercial per 2026 summaries; regenerate on a
  paid plan for business posts. Free accounts on the connector get "Unusual activity" blocks: one call at a time.
- **Model:** `eleven_v4` for narration; `eleven_multilingual_v2` for the steadiest long-form.
- **Voice first:** "The most important parameter ... is the voice you choose"; neutral voices are steadier.
- **Stability:** Natural (closest to the recording), Creative (more expressive, can hallucinate), Robust (stable,
  less responsive). Long lessons: Robust. Ads: Natural.
- **Length per request:** more than 250 characters; very short prompts are inconsistent.
- **Direction:** audio tags in square brackets (`[whispers]`, `[excited]`, `[sighs]`, `[curious]`), sparingly and
  only ones the voice could plausibly do. Ellipses add pause and weight; CAPS add emphasis. v3/v4 ignore `<break>`.
- **Pronunciation:** v4 accepts IPA between slashes (`/ˈhɜːrmiːz/`); alias rules or a .PLS dictionary
  (case-sensitive, first match wins).
- **Normalise text:** "$1,000,000" can be read "one thousand thousand dollars": spell out money, dates, phone numbers.
- **Consistency:** `previous_text`/`next_text` or `previous_request_ids`/`next_request_ids` (max 3), sequential
  requests, same voice and model; not on `eleven_v3`. `seed` helps but "determinism is not guaranteed".
- **Speed:** 0.7-1.2; extremes hurt quality. Cut words before speeding up.
- **Takes:** "If you need a consistent result, generate more than once and select the best": score them with `ear.py`.
