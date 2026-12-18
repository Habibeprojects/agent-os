"""Seed the go-to-market pack from the mined value bank.

The value bank already contains the sales assets. The objections the source
pre-empted are the sales page's FAQ. The numbers are proof points. The promise
is the headline. The `hype` bucket is the list of claims the user must never
repeat as their own. This turns all of that into a drafted, cited, gap-marked
scaffold instead of a blank template.

What comes out is working material, not a publishable page: quoted source lines
are SOURCE-VERBATIM and must be re-expressed before anything ships. Nothing is
invented — every testimonial, result and number the tool cannot source is left
as an explicit [GAP: ...].

Usage:
    python gtm_seed.py <build-folder-or-value_bank.json> --out <build-folder>
    python gtm_seed.py build/value_bank.json --brief build/brief.md --price 97
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

TYPE_ORDER = [
    "framework", "mechanic", "exact_input", "number", "conditional",
    "failure", "anti_pattern", "tool", "objection", "story", "hype",
]

# ---------------------------------------------------------------------------
# text helpers
# ---------------------------------------------------------------------------

OBJECTION_LEAD_INS = [
    r"i know what you'?re thinking,?",
    r"you'?re probably (thinking|wondering),?",
    r"you might be (thinking|wondering),?",
    r"you might (think|say|wonder),?",
    r"some(one|body) (will|might|is going to) say,?",
    r"people (always )?ask,?",
    r"the objection (here )?is( that)?,?",
    r"a lot of people (say|think),?",
    r"but what (if|about)",
    r"now,?",
    r"look,?",
    r"so,?",
    r"okay,?",
    r"and,?",
]
LEAD_IN_RE = re.compile(r"^\s*(?:" + "|".join(OBJECTION_LEAD_INS) + r")\s*", re.I)
QUOTE_OPEN_RE = re.compile(r"^\s*[\"'“‘]+")
FILLER_HEAD_RE = re.compile(r"^\s*(?:well|yeah|right|alright|um|uh)[\s,]+", re.I)

FIGURE_RE = re.compile(
    r"\$\s?\d[\d,]*(?:\.\d+)?\s?(?:k|m|million|billion)?"
    r"|\b\d+(?:\.\d+)?\s?(?:%|percent)"
    r"|\b\d+(?:\.\d+)?\s?x\b"
    r"|\b\d+\s?(?:hours?|minutes?|days?|weeks?|months?|years?|pages?|findings?|steps?|"
    r"clients?|urls?|words?|calls?|emails?|people)\b",
    re.I,
)
BARE_NUMBER_RE = re.compile(r"\b\d[\d,]*(?:\.\d+)?\b")

THUMB_STOPWORDS = set(
    """the a an and or but if then so to of in on at for it its is are was were be you your
    my our their i we he she they this that these those with from by as not no have has had
    do does did will would can could should about into over under more most just really very
    what which who how when where why there here dont don't cant can't im i'm""".split()
)

TOOL_NAME_RE = re.compile(
    r"\b(chatgpt|claude|gpt-?\d|gemini|midjourney|zapier|make\.com|n8n|airtable|notion|figma|"
    r"canva|webflow|wordpress|shopify|stripe|gumroad|kajabi|teachable|skool|calendly|hubspot|"
    r"google (?:ads|analytics|sheets|docs|drive)|meta ads|facebook ads|tiktok|semrush|ahrefs|"
    r"screaming frog|python|javascript|react|next\.?js|supabase|firebase|github|vercel|loom|"
    r"descript|obs|beehiiv|convertkit|mailchimp|substack)\b",
    re.I,
)

HYPE_REASONS = [
    (re.compile(r"\b(billion|trillion|million)[- ]dollar|market is worth|tam is|market size", re.I),
     "unsourced market size"),
    (re.compile(r"\$\s?\d[\d,.]*\s?(k|m)?\s?(a|per)\s?(month|week|day|year)", re.I),
     "income claim — not yours, and not verified"),
    (re.compile(r"\bguarantee|guaranteed|easiest money|passive income|overnight|in just \d+ days\b", re.I),
     "outcome guarantee — legally the most dangerous line on a sales page"),
    (re.compile(r"\b(everyone is|nobody is|explode|blow up|goldmine|game[- ]?changer)\b", re.I),
     "manufactured urgency / trend claim"),
]


def squeeze(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def cell(text: str, limit: int = 150) -> str:
    """Table-cell safe: no pipes, no newlines, bounded length."""
    out = squeeze(text).replace("|", "/")
    if len(out) > limit:
        out = out[: limit - 1].rstrip() + "…"
    return out


def clip(text: str, limit: int = 240) -> str:
    out = squeeze(text)
    if len(out) > limit:
        out = out[: limit - 1].rstrip() + "…"
    return out


def lower_first(text: str) -> str:
    text = squeeze(text)
    if not text:
        return text
    first = text.split()[0]
    if first.isupper() or (len(first) > 1 and first[1:].lower() != first[1:]):
        return text
    return text[0].lower() + text[1:]


def sentence_case(text: str) -> str:
    text = squeeze(text)
    if not text:
        return text
    return text[0].upper() + text[1:]


def strip_trailing_punct(text: str) -> str:
    return re.sub(r"[\s,.;:—-]+$", "", squeeze(text))


def first_sentence(text: str, limit: int = 180) -> str:
    parts = re.split(r"(?<=[.!?])\s+", squeeze(text))
    out = parts[0] if parts else squeeze(text)
    return clip(out, limit)


# where the source stops stating the doubt and starts answering it
ANSWER_TURN_RE = re.compile(
    r",?\s+(?:and (?:that|this|the answer)|but (?:here|the)|and here'?s|here'?s (?:why|the)|"
    r"the answer is|which is why|and (?:that )?is fine|and honestly|so let me)\b",
    re.I,
)


def objection_clause(text: str) -> str:
    """Turn a pre-empted objection into the doubt itself, in the buyer's voice."""
    body = squeeze(text)
    for _ in range(3):
        new = LEAD_IN_RE.sub("", QUOTE_OPEN_RE.sub("", FILLER_HEAD_RE.sub("", body)))
        if new == body:
            break
        body = new
    body = re.sub(r"^(but|and|so|well)\s+", "", body, flags=re.I)
    body = first_sentence(body, 160)
    # drop the source's own answer if it is tacked onto the same sentence
    cut = ANSWER_TURN_RE.search(body)
    if cut and len(body[: cut.start()].split()) >= 4:
        body = body[: cut.start()]
    body = re.sub(r"^(?:whether|that|if)\s+", "", body, flags=re.I)
    body = body.replace("“", "").replace("”", "").replace('"', "")
    body = body.strip("'‘’ ")
    return strip_trailing_punct(clip(body, 130))


NEGATIVE_OPENER_RE = re.compile(r"^(never|don'?t|do not|stop|avoid|no longer)\b", re.I)


def as_imperative(clause: str) -> str:
    """'never lead with X' stays as-is; 'discounting when they hesitate' gets a Stop."""
    clause = strip_trailing_punct(clause)
    if NEGATIVE_OPENER_RE.match(clause):
        return sentence_case(clause)
    return f"Stop {lower_first(clause)}"


def keywords(text: str, n: int = 3) -> list[str]:
    out: list[str] = []
    for w in re.findall(r"[A-Za-z$][A-Za-z0-9'$,.%-]*", text or ""):
        if w.lower().strip(".,'") in THUMB_STOPWORDS:
            continue
        out.append(w.strip(".,"))
        if len(out) >= n:
            break
    return out


def problem_clause(text: str) -> str:
    """Normalize a failure / anti-pattern line into a 'sound familiar' bullet."""
    body = FILLER_HEAD_RE.sub("", squeeze(text))
    body = re.sub(
        r"^(?:and|so|but|now|look|okay|the thing is|here'?s the thing|what happens is)[\s,]+",
        "", body, flags=re.I,
    )
    body = re.sub(r"^(?:the (?:mistake|problem|issue) (?:is|here is)(?: that)?)[\s,]+", "", body, flags=re.I)
    return strip_trailing_punct(first_sentence(body, 170))


def figures(text: str) -> list[str]:
    seen: list[str] = []
    for m in FIGURE_RE.finditer(text or ""):
        f = squeeze(m.group(0))
        if f.lower() not in [s.lower() for s in seen]:
            seen.append(f)
    return seen


def hype_reason(text: str) -> str:
    for rx, reason in HYPE_REASONS:
        if rx.search(text or ""):
            return reason
    return "unverified claim — the source's, not yours"


def tool_names(texts: list[str]) -> list[str]:
    found: dict[str, str] = {}
    for t in texts:
        for m in TOOL_NAME_RE.finditer(t or ""):
            raw = squeeze(m.group(0))
            key = raw.lower()
            if key not in found:
                found[key] = raw if raw[:1].isupper() else raw.title()
    return list(found.values())


def dedupe(items: list[dict], key: str = "text") -> list[dict]:
    seen: set[str] = set()
    out: list[dict] = []
    for it in items:
        k = re.sub(r"\W+", "", (it.get(key) or "").lower())[:110]
        if not k or k in seen:
            continue
        seen.add(k)
        out.append(it)
    return out


def cite(c: dict) -> str:
    return f"{c.get('lesson', '?')} @ {c.get('timestamp') or '--'}"


# ---------------------------------------------------------------------------
# brief parsing — lenient, works with a partial or missing brief
# ---------------------------------------------------------------------------

BRIEF_ALIASES = {
    "promise": "promise", "outcome": "promise", "topic and promise": "promise",
    "audience": "audience", "who it is for": "audience", "who": "audience",
    "format": "format", "format and length": "format",
    "voice": "voice", "delivery style": "voice", "style": "voice",
    "deliverable": "deliverable", "deliverables": "deliverable",
    "position": "position", "positioning": "position", "monetization": "position",
    "price": "price", "price point": "price", "pricing": "price",
    "their own assets": "assets", "your own assets": "assets", "assets": "assets",
    "own assets": "assets",
    "constraints": "constraints", "what must not appear": "constraints",
    "must not": "constraints",
    "assumptions i filled in": "assumptions", "assumptions": "assumptions",
    "product": "product", "product name": "product", "name": "product",
    "cta": "cta", "offer": "offer",
}

KEY_LINE_RE = re.compile(r"^\s*(?:[-*+]\s*)?\**\s*([A-Za-z][A-Za-z' /]{2,32}?)\s*\**\s*:\s*(.*)$")
HEADING_RE = re.compile(r"^\s*#{1,6}\s+(.+?)\s*$")


def parse_brief(path: Path | None) -> dict:
    if not path or not path.exists():
        return {}
    raw = path.read_text(encoding="utf-8", errors="ignore")
    data: dict[str, str] = {}
    current: str | None = None
    buffer: list[str] = []

    def flush() -> None:
        if current and buffer:
            joined = squeeze(" ".join(buffer))
            if joined and not data.get(current):
                data[current] = joined

    for line in raw.splitlines():
        h = HEADING_RE.match(line)
        if h:
            flush()
            buffer = []
            current = BRIEF_ALIASES.get(squeeze(h.group(1)).lower())
            continue
        m = KEY_LINE_RE.match(line)
        if m:
            flush()
            buffer = []
            key = BRIEF_ALIASES.get(squeeze(m.group(1)).lower())
            value = squeeze(m.group(2))
            current = key
            if key and value:
                data.setdefault(key, value)
                current = None
            continue
        if line.strip():
            buffer.append(line.strip())
        else:
            flush()
            buffer = []
    flush()
    return data


PRICE_RE = re.compile(r"\$\s?(\d[\d,]*)(?:\.(\d{2}))?\s?(k)?", re.I)


def parse_price(*sources: str | None) -> str | None:
    for s in sources:
        if not s:
            continue
        m = PRICE_RE.search(s)
        if m:
            base = m.group(1).replace(",", "")
            if m.group(3):
                return f"${int(base) * 1000:,}"
            return f"${int(base):,}"
        m2 = re.search(r"\b(\d[\d,]{1,6})\s?(usd|dollars?|eur)\b", s, re.I)
        if m2:
            return f"${int(m2.group(1).replace(',', '')):,}"
    return None


def price_value(price: str | None) -> int | None:
    if not price:
        return None
    m = re.search(r"(\d[\d,]*)", price)
    return int(m.group(1).replace(",", "")) if m else None


AGAINST_RE = re.compile(r"\b(positioned against|against|beats|vs\.?|instead of|compared to)\b", re.I)


def position_kind(position: str | None, deliverable: str | None, price: str | None = None) -> str:
    """Read the position line. Only the part before 'positioned against ...' counts —
    'paid course, positioned against free YouTube' is a paid course."""
    blob = f"{position or ''} ; {deliverable or ''}".lower()
    own = AGAINST_RE.split(blob)[0]
    if re.search(r"lead[- ]magnet|opt[- ]?in|email address", own):
        return "lead_magnet"
    if re.search(r"\bpaid\b|\bsell\b|\bcourse for sale\b", own) or price:
        return "paid"
    if re.search(r"client deliverable|client work|for clients|retainer|engagement", own):
        return "client"
    if re.search(r"\bfree\b|\bgiveaway\b", own):
        return "lead_magnet"
    return "paid"


POSITION_LABEL = {
    "lead_magnet": "free lead magnet (the price is an email address)",
    "client": "client deliverable (the price is the engagement)",
    "paid": "paid product",
}

# ---------------------------------------------------------------------------
# fallbacks used when the bank is thin
# ---------------------------------------------------------------------------

DEFAULT_OBJECTIONS = [
    "I don't have time to go through another course",
    "I've tried something like this before and it didn't work",
    "Can't I find all of this free on YouTube?",
    "Will this work for my situation specifically?",
    "It's too expensive / I can't justify the spend right now",
    "Who are you, and why should I learn this from you?",
]

DEFAULT_PROBLEMS = [
    "Bought the course, watched two lessons, never opened it again",
    "Followed a free tutorial and got stuck at the part it skipped",
    "Cobbled a process together and cannot repeat it reliably",
]


# ---------------------------------------------------------------------------
# markdown assembly
# ---------------------------------------------------------------------------

class Seed:
    def __init__(self, bank: dict, brief: dict, args) -> None:
        self.bank = bank
        self.brief = brief
        self.gaps: list[str] = []
        self.lines: list[str] = []

        cands = [c for c in bank.get("candidates", []) if isinstance(c, dict)]
        self.by_type: dict[str, list[dict]] = {t: [] for t in TYPE_ORDER}
        for c in cands:
            self.by_type.setdefault(c.get("type", "other"), []).append(c)
        for t, items in self.by_type.items():
            items.sort(key=lambda c: (not c.get("goal_hit"), c.get("lesson", "")))
            self.by_type[t] = dedupe(items)

        self.goal = squeeze(args.goal or bank.get("goal") or brief.get("promise") or "")
        self.promise = squeeze(args.promise or brief.get("promise") or "") or None
        self.audience = squeeze(args.audience or brief.get("audience") or "") or None
        self.price = args.price or parse_price(
            brief.get("price"), brief.get("position"), brief.get("offer")
        )
        if self.price and not self.price.startswith("$"):
            self.price = f"${int(re.sub(r'[^0-9]', '', self.price) or 0):,}"
        self.position = squeeze(brief.get("position") or "") or None
        self.kind = args.position or position_kind(self.position, brief.get("deliverable"), self.price)
        self.constraints = squeeze(brief.get("constraints") or "") or None
        self.own_assets = squeeze(brief.get("assets") or "") or None
        self.topic = self.goal or squeeze(bank.get("goal") or "") or "the topic"
        self.product = squeeze(
            args.product or brief.get("product") or ""
        ) or (sentence_case(self.topic) if self.topic != "the topic" else "Untitled product")

        self.objections = self.by_type.get("objection", [])[: args.max_objections]
        self.numbers = self.by_type.get("number", [])[: args.max_proof]
        self.hype = self.by_type.get("hype", [])
        self.problems = (self.by_type.get("failure", []) + self.by_type.get("anti_pattern", []))
        self.problems = dedupe(self.problems)[: args.max_objections]
        self.modules = dedupe(
            self.by_type.get("framework", []) + self.by_type.get("mechanic", [])
        )[:10]
        self.inputs = self.by_type.get("exact_input", [])
        self.tools = tool_names([c.get("text", "") for c in self.by_type.get("tool", [])])

        self.objection_clauses = [objection_clause(c.get("text", "")) for c in self.objections]
        self.objection_clauses = [o for o in self.objection_clauses if len(o) > 8]

    # -- small emitters ----------------------------------------------------

    def w(self, *lines: str) -> None:
        self.lines.extend(lines)

    def gap(self, text: str) -> str:
        self.gaps.append(text)
        return f"`[GAP: {text}]`"

    # -- headline generation ----------------------------------------------

    def headlines(self) -> list[dict]:
        out: list[dict] = []
        promise = self.promise
        obj = self.objection_clauses
        anti = [problem_clause(c.get("text", "")) for c in self.by_type.get("anti_pattern", [])]
        fails = [problem_clause(c.get("text", "")) for c in self.by_type.get("failure", [])]

        if promise:
            out.append({
                "pattern": "Straight outcome",
                "text": sentence_case(strip_trailing_punct(promise)),
                "note": "The control. Every other headline has to beat this one before you ship it.",
            })
            if obj:
                out.append({
                    "pattern": "Outcome + the blocker removed",
                    "text": f"How to {lower_first(strip_trailing_punct(promise))} — even if {lower_first(obj[0])}",
                    "note": f"Blocker taken from a real objection the source pre-empted (`{cite(self.objections[0])}`).",
                })
            if len(obj) > 1 and self.audience:
                out.append({
                    "pattern": "Audience call-out",
                    "text": f"{sentence_case(self.audience.split(',')[0].split('/')[0].strip())}: "
                            f"{lower_first(strip_trailing_punct(promise))} (without {lower_first(obj[1])})",
                    "note": "Name the reader in the first three words. Halves the bounce from cold traffic.",
                })
            n = max(3, min(7, len(self.modules) or 5))
            out.append({
                "pattern": "Numbered mechanism",
                "text": f"The {n}-step {lower_first(self.topic)} system that gets you to "
                        f"{lower_first(strip_trailing_punct(promise))}",
                "note": f"The {n} is the module count — change the headline if you change the curriculum, not the other way round.",
            })
        else:
            out.append({
                "pattern": "Straight outcome",
                "text": self.gap("the promise, as the buyer would say it — outcome, not subject. "
                                 "No brief was found, so no headline could be seeded"),
                "note": "Fill the brief's promise line first. Everything downstream keys off it.",
            })

        if anti:
            out.append({
                "pattern": "Contradiction",
                "text": f"Stop {lower_first(anti[0])}. {sentence_case(lower_first(strip_trailing_punct(promise or self.topic)))} instead.",
                "note": "Highest click rate, highest refund risk. Only use it if you can defend the contradiction on a live call.",
            })
        if fails:
            out.append({
                "pattern": "Cost of the current way",
                "text": f"What actually goes wrong: {lower_first(fails[0])}",
                "note": "Works on an audience that has already failed once. Weak on a cold, unaware audience.",
            })
        if self.audience:
            out.append({
                "pattern": "Mistake framing",
                "text": f"What most {lower_first(self.audience.split(',')[0].split('/')[0].strip())} get wrong about "
                        f"{lower_first(self.topic)} — and the fix",
                "note": "Safe, mid-performing. Good for the platform listing where a hard claim looks spammy.",
            })
        return out[:8]

    # -- sections ----------------------------------------------------------

    def head(self) -> None:
        by_type = self.bank.get("by_type") or {t: len(self.by_type.get(t, [])) for t in TYPE_ORDER}
        total = sum(v for v in by_type.values() if isinstance(v, int))
        self.w(
            f"# Go-to-market seed — {self.product}",
            "",
            "> [!WARNING] Working material, not a publishable page",
            "> Every quoted line here is **SOURCE-VERBATIM** — it is the source creator's wording,",
            "> kept only so you can see what you are answering. Rewrite every one before it reaches",
            "> a page, an email, or a thumbnail. Nothing on this page is invented: proof points and",
            "> objections are cited back to the source, and everything that needs your own evidence",
            "> is marked `[GAP: ...]`.",
            "",
        )
        rows = [
            ("Product", self.product),
            ("Promise", self.promise or self.gap("promise — outcome the buyer can name after finishing")),
            ("Audience", self.audience or self.gap("audience — level, situation, and what they already tried")),
            ("Position", f"{POSITION_LABEL[self.kind]}" + (f" — {self.position}" if self.position else "")),
            ("Price", self.price or self.gap("price point")),
            ("Source material", f"{total} candidates across {len([k for k, v in by_type.items() if v])} types"),
            ("Objections banked", str(len(self.by_type.get('objection', [])))),
            ("Numbers banked", str(len(self.by_type.get('number', [])))),
            ("Hype quarantined", str(len(self.hype))),
        ]
        self.w("| | |", "|---|---|")
        for k, v in rows:
            self.w(f"| **{k}** | {cell(v, 220)} |")
        self.w("")
        if self.constraints:
            self.w(
                "> [!IMPORTANT] Constraint from the brief",
                f"> {cell(self.constraints, 400)}",
                "",
            )
        self.w("+++", "")

    def section_do_not_claim(self) -> None:
        self.w("## 1. Do not claim", "")
        if not self.hype:
            self.w(
                "The miner found no hype in the source. That is unusual — read the densest lessons",
                "yourself before trusting it, especially any lesson where the creator talks about",
                "their own results.",
                "",
                "The rule stands anyway: ==you may not repeat a claim you cannot evidence yourself==.",
                "Every number on your page is either yours, or attributed out loud to whoever made it.",
                "",
            )
            return
        self.w(
            "> [!WARNING] These are the source's claims. They are not yours and they are not verified.",
            "> Repeating any of them on your page transfers the creator's legal and reputational risk",
            "> onto you, for free. If you have your own evidence for the same point, make the claim in",
            "> your own numbers and cite yourself. Otherwise, cut it.",
            "",
            f"{len(self.hype)} quarantined claims:",
            "",
            "| Claim (source's words) | Why it is quarantined | Citation |",
            "|---|---|---|",
        )
        for c in self.hype:
            self.w(f"| {cell(c.get('text', ''), 170)} | {hype_reason(c.get('text', ''))} | `{cite(c)}` |")
        self.w(
            "",
            "Three lines that must never appear on the page, regardless of the source:",
            "",
            "- Any income or result figure that is not yours and attributed.",
            "- Any guarantee of an outcome. Guarantee the refund, never the result.",
            "- Any deadline or seat count that is not real. Fake scarcity is the fastest way to lose a list.",
            "",
        )

    def section_headlines(self) -> None:
        self.w(
            "## 2. Headline slots", "",
            "The headline is the promise, stated as an outcome the buyer can picture. Not the subject,",
            "not the format, not the module count. Pick one, put the runners-up in the email subject",
            "lines and the video titles so nothing is wasted.",
            "",
        )
        for h in self.headlines():
            self.w(f"### {h['pattern']}", "", f"> {h['text']}", "", f"{h['note']}", "")
        self.w(
            "> [!TIP] The test",
            "> Read the headline to someone in the target audience and ask what they would get.",
            "> If they answer with the subject (\"it's about X\") instead of the outcome, it failed.",
            "",
        )
        sub = self.promise or self.topic
        self.w(
            "**Subheadline slot** — the headline makes the claim, the subheadline makes it believable:",
            "",
            f"> For {cell(lower_first(self.audience or 'the reader'), 120)} who "
            f"{self.gap('the specific situation they are in right now')}. "
            f"{sentence_case(lower_first(strip_trailing_punct(sub)))} in "
            f"{self.gap('realistic timeframe you can defend')}, using "
            f"{self.gap('the mechanism, named — what makes your way different')}.",
            "",
            "+++", "",
        )

    def section_fit(self) -> None:
        self.w("## 3. Who it is for / who it is not for", "")
        self.w(
            "The \"not for\" list is the one that sells. It makes the \"for\" list credible and it",
            "pre-refunds the people who would have churned.",
            "",
            "### This is for you if", "",
        )
        if self.audience:
            self.w(f"- You are {lower_first(cell(self.audience, 200))}")
        else:
            self.w(f"- {self.gap('audience line — who they are, level, situation')}")
        for clause in self.objection_clauses[:3]:
            self.w(f"- You have thought “{cell(clause, 120)}” and want that answered before you commit")
        for p in [problem_clause(c.get("text", "")) for c in self.problems[:2]]:
            if p:
                self.w(f"- You have already hit this: {cell(p, 140)}")
        if not self.objection_clauses and not self.problems:
            self.w(f"- {self.gap('two more qualifying lines — the bank had no objections or failures to seed them')}")
        self.w("", "### This is not for you if", "")
        self.w(
            f"- You want {self.gap('the outcome this explicitly does not deliver — name it, this is the credibility line')}",
            "- You are looking for a guaranteed result. Nothing here is guaranteed and you will be",
            "  told exactly where the method stops working.",
        )
        if self.hype:
            self.w("- You came for the income claims in the ads. This is a method, not a promise.")
        if self.constraints:
            self.w(f"- {cell(self.constraints, 200)} applies to you — see the brief's constraint line.")
        self.w("")

    def section_already_tried(self) -> None:
        self.w("## 4. What they have already tried — and why it failed", "")
        self.w(
            "This is the highest-converting block on any info-product page, because it proves you",
            "know their situation before you ask for money. Source lines below are raw material:",
            "rewrite each one in your reader's words, in second person, before it ships.",
            "",
            "### Sound familiar?", "",
        )
        seeded = 0
        for c in self.problems:
            line = problem_clause(c.get("text", ""))
            if len(line) < 12:
                continue
            self.w(f"- [ ] {cell(sentence_case(line), 190)} — `{cite(c)}`")
            seeded += 1
        if not seeded:
            for line in DEFAULT_PROBLEMS:
                self.w(f"- [ ] {line} — `DEFAULT, not from the source — confirm against your audience`")
            self.gaps.append(
                "confirm the 'sound familiar' bullets against your own audience — the source had no "
                "failure or anti-pattern material, so these are generic defaults"
            )
        self.w(
            "",
            "### Why the usual approach breaks", "",
            "One paragraph per bullet you keep. Name the approach, then the specific mechanical reason",
            "it fails — not \"they lack discipline\", but the step that is missing.",
            "",
        )
        anti = self.by_type.get("anti_pattern", [])[:5]
        if anti:
            self.w("Anti-patterns the source named, each of which is a paragraph you can write today:", "")
            for c in anti:
                self.w(f"- {cell(problem_clause(c.get('text', '')), 190)} — `{cite(c)}`")
            self.w("")
        self.w(
            f"- {self.gap('your own diagnosis — the one reason you think the usual way fails, which the source did not say')}",
            "", "+++", "",
        )

    def section_objections(self) -> None:
        self.w("## 5. Objections — the FAQ writes itself", "")
        if self.objections:
            self.w(
                f"{len(self.objections)} objections the source pre-empted. These are audience-level, not",
                "creator-level — the same buyer will bring them to your page. Each one below is drafted",
                "as a question plus a three-move answer: acknowledge, reframe, prove.",
                "",
            )
            for c, clause in zip(self.objections, self.objection_clauses):
                self.w(
                    f"### “{sentence_case(cell(clause, 130))}”", "",
                    f"*Source pre-empted this at* `{cite(c)}`", "",
                    f"- **Acknowledge:** say the doubt back, plainly, before you answer it. "
                    f"“Fair — {lower_first(clause)}.”",
                    f"- **Reframe:** {self.gap('the reason the doubt does not apply here — name the mechanism, not the vibe')}",
                    f"- **Prove:** {self.gap('your evidence for that reframe — a screenshot, a walkthrough, a refund policy. Never a borrowed number')}",
                    "",
                )
        else:
            self.w(
                "> [!WARNING] The source pre-empted no objections the miner could find",
                "> That is a gap in the source, not in your buyer. Below are the six objections every",
                "> info product has to answer regardless. Confirm each against your own audience — ask",
                "> five people in it what would stop them buying, and replace these with their words.",
                "",
            )
            for q in DEFAULT_OBJECTIONS:
                self.w(
                    f"### “{q}”", "",
                    "*Not from the source — generic default, confirm with real buyers.*", "",
                    f"- **Acknowledge:** {self.gap('say it back in their words')}",
                    f"- **Reframe:** {self.gap('why it does not apply to this offer')}",
                    f"- **Prove:** {self.gap('your evidence')}",
                    "",
                )
            self.gaps.append("interview five people in the audience for their real objections — the source supplied none")
        self.w(
            "> [!TIP] Placement",
            "> Answer the top two objections inside the page body, where the doubt first occurs.",
            "> The FAQ at the bottom is for the long tail — an objection that only appears in the FAQ",
            "> has already lost the reader by the time they reach it.",
            "", "+++", "",
        )

    def section_proof(self) -> None:
        self.w("## 6. Proof points — verify before you claim", "")
        if not self.numbers:
            self.w(
                "The bank holds no numbers. That is not a blocker, it is a positioning decision: with no",
                "figures you lead with **mechanism and specificity** instead of results — show the exact",
                "steps, the exact inputs, the exact failure modes. A page that explains precisely how",
                "something works outsells a page with a borrowed statistic.",
                "",
                f"- {self.gap('one number of your own, however small — a timing, a count, a before/after from your own work')}",
                "",
            )
        else:
            self.w(
                "> [!WARNING] Every figure below is the SOURCE'S number, not yours.",
                "> Verify it independently and attribute it, or replace it with your own. An unverified",
                "> number repeated on your page becomes your claim the moment you publish it.",
                "",
                "| Figure | Context (source's words) | Citation | Cleared? |",
                "|---|---|---|---|",
            )
            for c in self.numbers:
                figs = figures(c.get("text", ""))
                fig = cell(", ".join(figs[:3]), 40) if figs else "—"
                self.w(f"| **{fig}** | {cell(c.get('text', ''), 130)} | `{cite(c)}` | [ ] |")
            self.w(
                "",
                "Three ways to clear a figure, in order of preference:",
                "",
                "1. **Replace it** with the equivalent number from your own work. Always best.",
                "2. **Attribute it** out loud: “X reports N”, with a link. Legal, and weaker.",
                "3. **Cut it** and teach the mechanic without the figure. Costs you nothing on conversion",
                "   if the mechanic is specific.",
                "",
            )
        self.w("### Your own proof — the gaps only you can fill", "")
        if self.own_assets:
            self.w(f"From the brief, you said you have: {cell(self.own_assets, 300)}", "")
        self.w(
            f"- {self.gap('one screen recording of the method running on your own work — 60–90 seconds, unedited')}",
            f"- {self.gap('one before/after with a date on it')}",
            f"- {self.gap('testimonials — real ones only, with a name and permission. Do not write these yourself under any circumstances')}",
            f"- {self.gap('your credential line: one sentence on why you, not a bio')}",
            "",
            "> [!WARNING] The line you do not cross",
            "> No invented testimonials. No composite “representative” clients. No results you have not",
            "> personally produced. A page can convert without any of these — a fabricated one ends the",
            "> business when a single buyer checks.",
            "", "+++", "",
        )

    def section_inside(self) -> None:
        self.w("## 7. What is inside — curriculum blocks", "")
        self.w(
            "A buyer pays for a transformation but reads a deliverables list. Each module line should",
            "name an outcome, then the asset that proves it is included.",
            "",
        )
        if self.modules:
            self.w("| Module slot | Seeded from the source | Outcome the buyer gets |", "|---|---|---|")
            for i, c in enumerate(self.modules[:8], 1):
                self.w(
                    f"| M{i} | {cell(first_sentence(c.get('text', ''), 110), 110)} — `{cite(c)}` | "
                    f"[GAP: one observable outcome] |"
                )
            self.gaps.append("write one observable outcome per module (what they can do, not what you cover)")
            self.w("")
        else:
            self.w(f"- {self.gap('module list — the bank had no frameworks or mechanics to seed it')}", "")
        if self.inputs:
            self.w(
                f"**Templates and exact inputs** — {len(self.inputs)} candidates in the bank. These are the",
                "highest-perceived-value bullets on the page because they are the part nobody wants to",
                "build themselves. List them by name and count them:",
                "",
            )
            for c in self.inputs[:6]:
                self.w(f"- {cell(first_sentence(c.get('text', ''), 140), 140)} — `{cite(c)}`")
            self.w("")
        if self.tools:
            self.w(
                "**Stack named in the source** — use this to set expectations and to pre-empt the",
                "“do I need to pay for anything else” question:",
                "",
                "> " + ", ".join(self.tools[:14]),
                "",
                f"- {self.gap('mark each tool free / paid / optional, and state the real monthly cost of running the method')}",
                "",
            )

    def section_pricing(self) -> None:
        self.w("## 8. Pricing tiers", "")
        pv = price_value(self.price)
        if self.kind == "lead_magnet":
            self.w(
                "This is positioned as a **free lead magnet**, so the price is an email address and the",
                "“tier” question becomes: what does the free thing deliberately not do?",
                "",
                f"- **Free (this asset):** {cell(self.promise or self.topic, 150)} — complete and useful on its own.",
                f"- **The paid step:** {self.gap('the offer this leads to, and the specific thing it adds')}",
                f"- **The bridge:** {self.gap('the one sentence inside the asset that makes the next step obvious')}",
                "",
                "> [!TIP] Do not cripple the free asset",
                "> A lead magnet that withholds the useful part trains the reader to distrust the paid one.",
                "> Give the whole method. Sell the implementation, the speed, or the feedback.",
                "",
            )
        elif self.kind == "client":
            self.w(
                "Positioned as a **client deliverable**. Tiers here are scope, not content.",
                "",
                "| Tier | Scope | Price |",
                "|---|---|---|",
                f"| Audit / diagnosis | The method run once, findings written up | {self.price or '[GAP: price]'} |",
                "| Implementation | You run it and hand over the working result | [GAP: 3-5x the audit] |",
                "| Retainer | Ongoing, with a defined cadence | [GAP: monthly] |",
                "",
                f"- {self.gap('what is explicitly out of scope at each tier — this is where client work bleeds')}",
                "",
            )
        else:
            self.w(
                "Three tiers is the working default: one to buy, one to anchor against, one to make the",
                "middle look sensible. Price off the value bank — the tier that includes the exact inputs",
                "and templates carries the margin, because that is the part the buyer cannot rebuild.",
                "",
                "| Tier | What is in it | Price | Why it exists |",
                "|---|---|---|---|",
            )
            core = self.price or "[GAP: core price]"
            plus = f"${pv * 3:,}" if pv else "[GAP: ~3x core]"
            top = f"${pv * 8:,}" if pv else "[GAP: ~8x core]"
            mod_count = len(self.modules) or 0
            inputs_count = len(self.inputs)
            self.w(
                f"| **Core** | The full method: {mod_count or '[GAP: N]'} modules, the workbook | {core} | "
                f"The one you actually expect to sell |",
                f"| **Complete** | Core + {inputs_count or '[GAP: N]'} templates and exact inputs + "
                f"[GAP: one thing only you can offer] | {plus} | Carries the margin; the templates are the reason |",
                f"| **Done-with-you** | Complete + [GAP: live sessions / review / access, with a real cap] | {top} | "
                f"Anchor. Even at low volume it makes Complete read as the sensible choice |",
                "",
            )
            if not pv:
                self.gaps.append("set the core price — no price was found in the brief, so the tier math is unseeded")
            self.w(
                "Decisions to make before the page goes live:",
                "",
                "- [ ] Payment plan? (Adds volume, adds failed-payment admin. Only above ~$300.)",
                "- [ ] Order bump — one cheap, obviously-related add-on at checkout.",
                "- [ ] Refund policy, stated plainly. Guarantee the refund, never the result.",
                f"- [ ] Launch price vs list price — and whether the increase is real. {self.gap('the date the price actually changes, or drop the framing')}",
                "",
            )
        self.w("+++", "")

    def section_emails(self) -> None:
        self.w("## 9. Email launch sequence — seeded", "")
        self.w(
            "Six emails over six days, one job each. Full doctrine and the no-sale follow-up live in",
            "`references/offer-ladder.md` §6. Subject lines below are seeded from the bank — rewrite them,",
            "they are the source's phrasing.",
            "",
        )
        top_problem = problem_clause(self.problems[0].get("text", "")) if self.problems else None
        top_obj = self.objection_clauses[0] if self.objection_clauses else None
        second_obj = self.objection_clauses[1] if len(self.objection_clauses) > 1 else None
        top_fig = figures(self.numbers[0].get("text", ""))[:1] if self.numbers else []
        emails = [
            ("1", "Day 0, morning", "Name the problem",
             f"“{cell(sentence_case(top_problem), 70)}”" if top_problem
             else f"[GAP: subject from the reader's problem]",
             "No pitch. One problem, described so precisely they assume you have watched them work."),
            ("2", "Day 1", "Show the mechanism",
             f"Why {lower_first(self.topic)} keeps failing" if self.topic != "the topic"
             else "[GAP: mechanism subject]",
             "Teach the actual method in the email. The offer is one line at the bottom."),
            ("3", "Day 2", "Proof and demo",
             f"{top_fig[0]} — here is the walkthrough" if top_fig else "[GAP: proof subject]",
             "Your own screen recording. If the only number available is the source's, do not use a number — show the process instead."),
            ("4", "Day 3", "Kill the top objection",
             f"“{cell(sentence_case(top_obj), 70)}”" if top_obj else "[GAP: objection subject]",
             "One objection, answered completely. Link to the section on the page that handles it."),
            ("5", "Day 4", "Who it is not for",
             f"Don't buy this if {lower_first(second_obj)}" if second_obj else "This is not for everyone",
             "Disqualify out loud. This email consistently produces sales, because it is the only one that is not selling."),
            ("6", "Day 5", "Close",
             "Last day at this price" if self.price else "[GAP: close subject — only if the deadline is real]",
             "A real deadline or none. Recap the offer, the price, the refund policy, and stop."),
        ]
        self.w("| # | Send | Job | Seeded subject | What it does |", "|---|---|---|---|---|")
        for num, when, job, subject, does in emails:
            self.w(f"| {num} | {when} | {job} | {cell(subject, 80)} | {cell(does, 150)} |")
        self.w(
            "",
            "**When nobody buys:** do not resend the close. Send one email a week later asking the",
            "non-buyers a single question — what stopped you — and reply to every answer by hand. That",
            "reply thread is the next version of the sales page.",
            "",
            f"- {self.gap('your sending platform and list size — sequence timing changes below ~200 subscribers')}",
            "", "+++", "",
        )

    def section_launch_assets(self) -> None:
        self.w("## 10. Launch assets", "")
        promise = self.promise or self.topic
        obj = self.objection_clauses
        fails = [problem_clause(c.get("text", "")) for c in self.by_type.get("failure", [])]

        self.w("### Video titles", "")
        titles = [
            ("Outcome", f"How I {lower_first(strip_trailing_punct(promise))}"),
            ("Timeframe", f"{sentence_case(lower_first(strip_trailing_punct(promise)))} — "
                          f"{self.gap('real timeframe')}"),
        ]
        if obj:
            titles.append(("Objection", f"{sentence_case(lower_first(obj[0]))}? Do this instead"))
        if fails:
            titles.append(("Mistake", f"The mistake that kills this: {cell(lower_first(fails[0]), 90)}"))
        if self.tools:
            titles.append(("Tool-led", f"{self.tools[0]} for {lower_first(self.topic)} — the full workflow"))
        titles.append(("Contrarian", f"{self.gap('the thing everyone recommends that you think is wrong')} — and what to do instead"))
        for angle, t in titles:
            self.w(f"- **{angle}:** {t}")
        self.w(
            "",
            "Front-load the outcome in the first four words — mobile truncates the rest.",
            "",
            "### Thumbnail text", "",
            "Three to five words, readable at thumbnail size, never a restatement of the title.",
            "",
        )
        thumbs = []
        if obj:
            thumbs.append(" ".join(obj[0].split()[:4]).upper())
        if fails:
            thumbs.append(" ".join(fails[0].split()[:3]).upper() + "?")
        thumbs.append(" ".join(strip_trailing_punct(promise).split()[:4]).upper())
        for t in thumbs[:4]:
            self.w(f"- `{cell(t, 40)}`")
        self.w(
            f"- {self.gap('one thumbnail that is a screenshot of the real result, with no text at all — test it against the text versions')}",
            "",
            "### Platform / course description", "",
            "First two lines are all that shows before the fold. Outcome, then who it is for, then the",
            "list of what is included — in that order.",
            "",
            f"> {sentence_case(lower_first(strip_trailing_punct(promise)))}. "
            f"For {cell(lower_first(self.audience or '[GAP: audience]'), 130)}.",
            ">",
            f"> {self.gap('two sentences on the method and what makes it different')}",
            ">",
            f"> **Included:** {len(self.modules) or '[GAP: N]'} modules · "
            f"{len(self.inputs) or '[GAP: N]'} templates · "
            f"{self.gap('workbook / PDF / community — whatever is actually in it')}",
            ">",
            f"> **Not included:** {self.gap('be specific — this line does more for conversion than any feature bullet')}",
            "",
            "### Short-form hooks", "",
            "First three seconds. One idea, no setup.",
            "",
        )
        hooks = []
        if obj:
            hooks.append(f"“{sentence_case(cell(obj[0], 90))}” — here is why that stops mattering.")
        if len(obj) > 1:
            hooks.append(f"If you have ever thought “{cell(obj[1], 80)}”, this is for you.")
        for f in fails[:2]:
            hooks.append(f"Most people stop here: {cell(f, 100)}")
        for c in self.by_type.get("anti_pattern", [])[:2]:
            hooks.append(f"Stop {cell(lower_first(problem_clause(c.get('text', ''))), 90)}")
        if not hooks:
            hooks.append(self.gap("hooks — the bank had no objections, failures or anti-patterns to seed them"))
        for h in hooks[:6]:
            self.w(f"- {h}")
        self.w("", "+++", "")

    def section_checklist(self) -> None:
        self.w("## 11. Gap checklist", "")
        if self.gaps:
            self.w(
                f"{len(self.gaps)} things only you can supply. The page is not publishable until every",
                "one is closed or deliberately cut.",
                "",
            )
            seen: set[str] = set()
            for g in self.gaps:
                key = g.lower()[:80]
                if key in seen:
                    continue
                seen.add(key)
                self.w(f"- [ ] {cell(g, 220)}")
        else:
            self.w("No gaps recorded — which almost certainly means the brief was unusually complete. Re-read anyway.")
        self.w(
            "",
            "## 12. Before you publish", "",
            "- [ ] Every sentence is mine. No source wording survives anywhere on the page.",
            "- [ ] Every number is mine and dated, or attributed out loud to its source.",
            "- [ ] No testimonial that a real named person did not give me.",
            "- [ ] No guaranteed outcome. The refund is guaranteed; the result is not.",
            "- [ ] Every deadline and seat count is real and I can show the mechanism enforcing it.",
            "- [ ] The “not for you” block is on the page and is specific.",
            "- [ ] The top two objections are answered in the body, not only in the FAQ.",
            "- [ ] Refund policy is one sentence a stranger can understand.",
            "- [ ] I can defend every claim on a live call with a buyer.",
            "",
        )

    def build(self) -> str:
        self.head()
        self.section_do_not_claim()
        self.section_headlines()
        self.section_fit()
        self.section_already_tried()
        self.section_objections()
        self.section_proof()
        self.section_inside()
        self.section_pricing()
        self.section_emails()
        self.section_launch_assets()
        self.section_checklist()
        return "\n".join(self.lines).rstrip() + "\n"

    def payload(self) -> dict:
        return {
            "status": "ok",
            "product": self.product,
            "promise": self.promise,
            "audience": self.audience,
            "price": self.price,
            "position": self.kind,
            "headlines": self.headlines(),
            "do_not_claim": [
                {"text": squeeze(c.get("text", "")), "reason": hype_reason(c.get("text", "")), "citation": cite(c)}
                for c in self.hype
            ],
            "objections": [
                {"question": objection_clause(c.get("text", "")), "source_text": squeeze(c.get("text", "")),
                 "citation": cite(c)}
                for c in self.objections
            ] or [{"question": q, "source_text": None, "citation": "DEFAULT"} for q in DEFAULT_OBJECTIONS],
            "proof_points": [
                {"figures": figures(c.get("text", "")), "context": squeeze(c.get("text", "")),
                 "citation": cite(c), "verified": False}
                for c in self.numbers
            ],
            "already_tried": [
                {"text": problem_clause(c.get("text", "")), "type": c.get("type"), "citation": cite(c)}
                for c in self.problems
            ],
            "module_seeds": [
                {"text": first_sentence(c.get("text", ""), 160), "type": c.get("type"), "citation": cite(c)}
                for c in self.modules
            ],
            "templates_seeds": [
                {"text": first_sentence(c.get("text", ""), 160), "citation": cite(c)} for c in self.inputs[:12]
            ],
            "tools": self.tools,
            "gaps": sorted(set(self.gaps)),
        }


# ---------------------------------------------------------------------------
# cli
# ---------------------------------------------------------------------------

def resolve_bank(raw: str) -> Path | None:
    p = Path(raw).expanduser().resolve()
    if p.is_dir():
        cand = p / "value_bank.json"
        return cand if cand.exists() else None
    return p if p.exists() else None


def main(argv) -> int:
    ap = argparse.ArgumentParser(
        description="Seed a go-to-market pack from a mined value bank."
    )
    ap.add_argument("input", help="value_bank.json, or the build folder containing it")
    ap.add_argument("--brief", help="brief.md from the intake. Defaults to <build>/brief.md when present")
    ap.add_argument("--out", help="Output folder. Defaults to the value bank's folder")
    ap.add_argument("--promise", help="Override the brief's promise")
    ap.add_argument("--audience", help="Override the brief's audience")
    ap.add_argument("--price", help="Price point, e.g. 97 or $97")
    ap.add_argument("--product", help="Product name used in headings")
    ap.add_argument("--goal", help="Course topic. Defaults to the value bank's goal")
    ap.add_argument("--position", choices=["paid", "lead_magnet", "client"],
                    help="Override the position inferred from the brief")
    ap.add_argument("--max-objections", type=int, default=12, help="Objections drafted in full (default 12)")
    ap.add_argument("--max-proof", type=int, default=20, help="Proof points tabled (default 20)")
    args = ap.parse_args(argv)

    bank_path = resolve_bank(args.input)
    if not bank_path:
        print(json.dumps({"status": "error", "error": f"No value_bank.json found at {args.input}"}))
        return 2
    try:
        bank = json.loads(bank_path.read_text(encoding="utf-8", errors="ignore"))
    except (json.JSONDecodeError, OSError) as exc:
        print(json.dumps({"status": "error", "error": f"Could not read {bank_path}: {exc}"}))
        return 3
    if not isinstance(bank, dict):
        print(json.dumps({"status": "error", "error": "value_bank.json is not an object"}))
        return 3

    build_dir = bank_path.parent
    brief_path = Path(args.brief).expanduser().resolve() if args.brief else (build_dir / "brief.md")
    brief = parse_brief(brief_path if brief_path.exists() else None)

    out_dir = Path(args.out).expanduser().resolve() if args.out else build_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    seed = Seed(bank, brief, args)
    md = seed.build()
    md_path = out_dir / "gtm-seed.md"
    md_path.write_text(md, encoding="utf-8")

    payload = seed.payload()
    payload["source_value_bank"] = str(bank_path)
    payload["brief"] = str(brief_path) if brief else None
    json_path = out_dir / "gtm-seed.json"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps({
        "status": "ok",
        "markdown": str(md_path),
        "json": str(json_path),
        "brief_found": bool(brief),
        "position": seed.kind,
        "price": seed.price,
        "objections_drafted": len(payload["objections"]),
        "objections_from_source": len(seed.objections),
        "proof_points": len(payload["proof_points"]),
        "do_not_claim": len(payload["do_not_claim"]),
        "already_tried": len(payload["already_tried"]),
        "module_seeds": len(payload["module_seeds"]),
        "gaps": len(payload["gaps"]),
        "words": len(md.split()),
        "next": "Read gtm-seed.md top to bottom, close the gap checklist, then build it with build_doc.py",
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
