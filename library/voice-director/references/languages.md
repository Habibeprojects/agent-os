# Languages: French, Arabic, Moroccan Darija

Researched 2026-10-08; no head-to-head listening study exists, so treat every choice as a candidate to test.

| Language | Best options | Notes |
|---|---|---|
| English | Gemini 3.8 (library or designed voice) | Pick a neutral accent for a global audience; library has en-US/GB/CA/AU/IE/ZA/IN/NZ voices |
| French | Gemini 3.8 (French voices or designed `fr-FR` voice); Azure HD `fr-FR-Vivienne` / `fr-FR-Remy` (DragonHDLatestNeural) | Azure says its older multilingual voices have less "contextual awareness" |
| Modern Standard Arabic | Gemini (`ar-001` voices, 29 seen), Chirp 3 HD `ar-XA` | Fine for formal content |
| Egyptian Arabic | Gemini (`ar-EG`, 92 voices) | Not a substitute for Darija |
| **Moroccan Darija** | Azure `ar-MA-MounaNeural` / `ar-MA-JamalNeural` (only official Moroccan locale, standard not HD); ElevenLabs library voice "GHIZLANE" (labelled Darija, unreviewed); open-source SpeechT5 fine-tuned on DODa (huggingface.co/spaces/HAMMALE/speecht5-darija) | Google has no Darija. None is proven: test before promising |

## Testing a Darija (or any new-language) voice
1. Write 20-30 lines in both Arabic script and Latin script (Arabizi), including French code-switching, numbers,
   prices in dirhams, and place names.
2. Generate each line with every candidate.
3. The ear can't judge Darija (its transcriber is English-only): skip `ear.py` words; DNSMOS still flags artifacts.
4. Ask the user to have 2-3 native speakers rate the candidates blind (A/B), then keep one voice per language for
   the whole brand.

## Writing for a non-English voice
- Inline Gemini tags stay in English even inside French or Arabic text (`<short pause>`).
- Numbers: write them as spoken in that language ("deux cent quarante-neuf euros").
- Mixed-language lines (Darija + French) are the hardest case: test them explicitly.
