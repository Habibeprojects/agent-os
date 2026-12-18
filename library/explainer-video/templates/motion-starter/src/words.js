// Word times for motion pages: animate on the spoken word, never on fixed seconds.
// words.json comes from scripts/word_times.py (absolute times on the film clock): { "v1": [{ w, s, e }, ...], ... }
//   import timing from "@timing"; import WORDS from "@words"; import { makeW } from "./words.js";
//   const W = makeW(timing, WORDS);
//   W("v5", "scouts")                 start of the first "scouts" in line v5
//   W("v5", "read", { after: 21.0 })  first match at/after a time (repeated words)
//   W("v9", "day", { frac: 0.85 })    fallback to 85% of the line ONLY if the word is missing (say so on purpose)
// A missing word without `frac` throws and names the words whisper did hear in that line: numbers often come back as
// digits ("3", "000") and names spelled differently, so pick a word that exists instead of guessing a time.
const norm = (s) => String(s).toLowerCase().replace(/[^a-z0-9']/g, "");
export function makeW(timing, words) {
  const L = Object.fromEntries((timing.lines || []).map((l) => [l.id, l]));
  return function W(line, word, opts = {}) {
    const l = L[line];
    if (!l) throw new Error(`W: no line "${line}" in timing.json (lines: ${Object.keys(L).join(", ")})`);
    const after = opts.after ?? 0;
    const hit = (words[line] || []).find((x) => norm(x.w) === norm(word) && x.s >= after && x.s <= l.end + 0.05);
    if (hit) return hit.s;
    if (opts.frac != null) return l.start + (l.end - l.start) * opts.frac;
    const heard = (words[line] || []).filter((x) => x.s <= l.end + 0.05).map((x) => x.w).join(" ");
    throw new Error(`W: "${word}" not heard in ${line}${after ? ` after ${after} s` : ""}. Heard: ${heard || "(no words: run word_times.py)"}. Use one of these, or pass { frac }.`);
  };
}
