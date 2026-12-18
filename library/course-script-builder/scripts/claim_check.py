"""Deterministic claim and safety scan for scripts, assets, lead magnets and case studies.

Mechanises the parts of Gates 4, 5 and 7 that do not need judgement. It flags;
a clinician and the user judge. A clean run is not clinical review.

Checks (id → severity):
  clinical.dose-unmarked        dose/range stated with no citation or [NEEDS VERIFY]   high
  clinical.claim-unmarked       clinical/medication/integrative claim, no marker      medium
  clinical.absolute-language    "cures", "no side effects", "always safe", "100%"     high
  clinical.no-safety-section    clinician script without a SAFETY section            medium
  audience.patient-directed     "take X mg", "increase your dose" in clinician/general high
  audience.individual-advice    "in your case", "I recommend you" in patient material  high
  audience.clinician-detail     prescribing detail inside patient-facing material     medium
  ai.autonomy                   AI diagnosing/prescribing/deciding without review     high
  privacy.phi-pattern           MRN, DOB, patient name patterns                       high
  privacy.unapproved-tool       paste patient data into a consumer AI tool            high
  marketing.guarantee           guaranteed results/income/patients                   high
  marketing.superiority         "the only", "clinically proven" (uncited), "#1"      medium
  marketing.fake-scarcity       "only N spots", "ends tonight"                       medium
  marketing.vulnerability       fear/urgency aimed at people in distress             medium
  proof.testimonial-no-consent  quoted testimonial without a [consent: ...] tag      medium
  proof.result-no-metric        "increased by 40%" with no metric/measurement note   high
  proof.causal-no-confounders   "led to", "because of" with no confounder note       medium
  proof.category-mix            business metric and clinical outcome in one claim    high
  disclaimer.missing            no disclaimer block in a clinical/patient/general doc medium
  evidence.review-date-missing  clinical doc without a review/accessed date          low

Audience is read from a header line like `**Audience:** patient` (or
`Audience: clinician`) unless --audience is passed. Modes: content (default),
case-study (adds the proof.* checks with stricter thresholds), marketing, all.

Exit codes: 0 clean at the fail threshold, 1 findings at or above it
(default high), 2 bad input.

Usage:
    python claim_check.py build/script --out build/qa
    python claim_check.py build/lead-magnet/guide.md --audience general --mode marketing
    python claim_check.py build/case-study/narrative.md --mode case-study
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path

TEXT_EXTS = {".md", ".txt"}
OWN_OUTPUTS = {"claim_check.md", "script_lint.md", "prep-checklist.md", "similarity.md", "voice_lint.md",
               "value_bank.md", "course_digest.md", "qa-report.md", "source_inventory.md",
               "coverage_ledger.md", "source_ledger.md", "consensus.md", "gtm-seed.md"}
SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}

NON_SPOKEN_HEADINGS = ("references", "fact-check", "source ledger", "gaps", "production sidebar",
                       "repurpose", "slides", "assets to prepare")

# --- markers that make a claim "covered" ------------------------------------
MARKER_RE = re.compile(
    r"\[NEEDS VERIFY[:\]]|\[verified[:\]]|\(verified[:)]|\[(?:ref|cite|source)\s*[:\]]|\[\d{1,3}\]|"
    r"\bdoi:|https?://|\(source:|@\s?\d{1,2}:\d{2}|\b(?:guideline|label|SmPC|FDA|EMA|NICE|APA|CANMAT|"
    r"BAP|WFSBP|Cochrane|meta-analysis|systematic review|RCT|trial)\b|\[GAP:|"
    r"(?:—|-)\s*(?:user|clinical) experience\b|\b(?:in|from) my (?:own )?(?:practice|experience)\b|"
    r"\bmy (?:working )?hypothesis\b|\b(?:my|an|one) opinion\b|\bexpert opinion\b", re.I)

DOSE_RE = re.compile(
    r"\b\d+(?:[.,]\d+)?\s?(?:–|-|to)?\s?\d*(?:[.,]\d+)?\s?(?:mg|mcg|µg|ug|g|IU|mEq|mL|ml)\b(?:\s?(?:/|per)\s?(?:day|d|kg|dose|week))?", re.I)
DOSE_QUALIFIER_RE = re.compile(
    r"\b(?:adult|adults|paediatric|pediatric|older adult|elderly|pregnan|lactat|hepatic|renal|"
    r"according to|per the|as of|checked|label|guideline|in the trial|in this study|population)\b", re.I)

# Assertion-shaped clinical statements. Process language ("run the interaction check",
# "side-effect burden", "efficacy data") is deliberately not matched — it is not a claim.
CLINICAL_CLAIM_RE = re.compile(
    r"\b(?:(?:is|are|remains?|considered) (?:a |the )?(?:first|second)[- ]line|(?:is|are) contraindicated (?:in|with|for)|"
    r"interacts? with\b|(?:drug|supplement|herb)[- ](?:drug[- ])?interactions? (?:with|between)|"
    r"(?:titrat\w*|taper\w*|increase|decrease|reduc\w*)\b.{0,20}\b(?:by|to|over)\s+\d|"
    r"black[- ]box warning|half[- ]life (?:is|of)|serotonin syndrome|QTc? prolong\w*|hyponatr\w*|"
    r"(?:is|are) (?:effective|efficacious|safe|superior|inferior|well[- ]tolerated)\b|"
    r"(?:reduces?|improves?|relieves?|treats?|prevents?) (?:depression|anxiety|insomnia|relapse|mania|psychosis|symptoms of)|"
    r"evidence (?:shows|suggests|supports|demonstrates)|(?:recommended|usual|typical|starting|maximum|target) dose|"
    r"(?:common|serious|main|frequent) (?:side[- ]effects?|adverse (?:effect|event)s?) (?:include|are|of)|"
    r"(?:requires?|needs?|warrants?) (?:baseline |regular |ongoing )?(?:monitoring|ECG|liver|renal|lab)\b|"
    r"efficacy of|(?:has|have) (?:shown|demonstrated) efficacy|remission rates? (?:of|were|are)|response rates? (?:of|were|are)|"
    r"number needed to treat|\bNNT\b)", re.I)

ABSOLUTE_RE = re.compile(
    r"\b(?:cures?|cured|curing|no side[- ]effects|(?:always|completely|totally|entirely) safe|"
    r"100\s?%\s?(?:effective|safe|success)|works for everyone|guaranteed to (?:work|help)|"
    r"risk[- ]free|proven to cure|never (?:fails|harms))\b", re.I)

PATIENT_DIRECTED_RE = re.compile(
    r"\b(?:you should (?:take|start|stop|increase|decrease|add)|(?:take|start with|increase to|reduce to)\s+\d+\s?(?:mg|mcg|g|IU)|"
    r"(?:increase|decrease|double|halve|skip|stop) your (?:dose|medication|meds|pills|tablets)|"
    r"stop taking your|add (?:this|the supplement) to your (?:regimen|medication))\b", re.I)

INDIVIDUAL_ADVICE_RE = re.compile(
    r"\b(?:in your case|for you specifically|i recommend (?:that )?you (?:take|start|stop)|your doctor is wrong|"
    r"you (?:don'?t|do not) need (?:a|your) (?:doctor|prescriber|clinician))\b", re.I)

CLINICIAN_DETAIL_RE = re.compile(
    r"\b(?:prescrib\w*|titrat\w*|mg/kg|contraindicated in|CYP\d[A-Z]\d*|pharmacokinetic|dose[- ]adjust\w*|"
    r"differential diagnosis|off[- ]label)\b", re.I)

AI_AUTONOMY_RE = re.compile(
    r"\b(?:(?:let|have|allow) (?:the )?(?:ai|chatgpt|claude|gemini|model|bot|assistant) (?:decide|diagnose|prescribe|manage|triage)|"
    r"(?:ai|chatgpt|claude|gemini|the model|the bot) (?:will |can |to )?(?:diagnos\w*|prescrib\w*|decid\w+ (?:the )?(?:treatment|dose|medication)|manag\w+ (?:the )?patients?)|"
    r"automatically (?:prescrib\w*|diagnos\w*|adjust\w* (?:the )?dose)|"
    r"(?:without|no need for|skip) (?:clinician|human|physician|doctor) (?:review|oversight|sign[- ]off|check)|"
    r"(?:no|without) human (?:in the loop|review))\b", re.I)
AI_SAFE_RE = re.compile(r"\b(?:never|not|don'?t|do not|must not|should not|avoid)\b", re.I)

PHI_RE = re.compile(
    r"\b(?:MRN|medical record (?:number|no\.?)|patient (?:name|id|identifier)|DOB|date of birth|SSN|social security)\s*[:#]?\s*[A-Z0-9]", re.I)
PHI_DOB_RE = re.compile(r"\b(?:born|dob)\b.{0,20}\b\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}\b", re.I)

UNAPPROVED_TOOL_RE = re.compile(
    r"\b(?:paste|upload|enter|drop|feed|copy)\b.{0,60}\b(?:patient(?:'s)?|clinical|session|therapy|intake|progress) (?:notes?|records?|data|history|transcript|details?|information)\b.{0,80}\b(?:chatgpt|claude|gemini|copilot|an? (?:free|consumer|public) ai|ai tool|llm)\b", re.I)
UNAPPROVED_SAFE_RE = re.compile(r"\b(?:approved|BAA|business associate|de-?identif\w*|synthetic|dummy|never|do not|don'?t|not)\b", re.I)

GUARANTEE_RE = re.compile(
    r"\b(?:guarantee[ds]?\s+(?:results?|income|revenue|patients?|clients?|growth|success|outcomes?)|"
    r"(?:double|triple|10x)\s+your\s+(?:income|revenue|practice|patients|clients)|"
    r"(?:six|6|seven|7)[- ]figure|\$\s?\d[\d,.]*\s?k?\s?(?:per|a|/)\s?(?:month|week|day|year)|results (?:are )?typical|"
    r"you will (?:get|make|earn|attract)\s+(?:\d|more))\b", re.I)
EVIDENCE_TAG_RE = re.compile(r"\[(?:measured|metric|evidence|source)\s*[:\]]|\bmeasured\b|\bmeasurement\b|\bstart(?:ing)? value\b|\bend(?:ing)? value\b", re.I)

SUPERIORITY_RE = re.compile(
    r"\b(?:the only (?:course|program|clinician|method|approach)|the best (?:course|program|clinician|method|treatment)|"
    r"#\s?1\b|number one|clinically proven|scientifically proven|world[- ]class|revolutionary|breakthrough)\b", re.I)

SCARCITY_RE = re.compile(
    r"\b(?:only \d+ (?:spots?|seats?|places?) (?:left|remain\w*)|(?:offer|price|doors?) (?:ends?|closes?) (?:tonight|today|at midnight)|"
    r"last chance|act now|limited time only|closing soon)\b", re.I)

VULNERABILITY_RE = re.compile(
    r"\b(?:if you(?:'re| are) (?:desperate|suffering|in crisis|at rock bottom)|before it'?s too late|can'?t afford to wait|"
    r"don'?t let (?:your )?(?:depression|anxiety|illness) win)\b.{0,120}\b(?:buy|enrol|enroll|sign up|book|join|purchase)\b", re.I | re.S)

TESTIMONIAL_RE = re.compile(
    r"(?:^\s*>\s*[\"“].{20,}[\"”]\s*(?:—|–|-)\s*[A-Z][\w.]+|\btestimonial|\bsays?:\s*[\"“]|[\"”]\s*(?:—|–|-)\s*(?:Dr|Mrs?|Ms)\.?\s+[A-Z])", re.M)
CONSENT_TAG_RE = re.compile(r"\[consent\s*[:\]]|\bconsent(?:ed)? (?:on|recorded|obtained)\b|\bwith permission\b", re.I)

RESULT_RE = re.compile(
    r"\b(?:increased|decreased|grew|saved|reduced|cut|doubled|tripled|improved|boosted|went from|rose|fell|dropped)\b.{0,60}?"
    r"(?:\d+(?:[.,]\d+)?\s?%|\d+\s?(?:x|hours?|hrs|minutes?|leads?|clients?|patients?|consults?|bookings?|subscribers?|sales|\$|dollars?)|\$\s?\d)", re.I)
METRIC_NOTE_RE = re.compile(r"\[metric\s*[:\]]|\bmeasured\b|\bmeasurement\b|\bbaseline\b|\bstart(?:ing)? value\b|\bwindow\b|\bsource system\b|\bcategory\s*[:\]]", re.I)
CAUSAL_RE = re.compile(r"\b(?:led to|resulted in|caused|because of|thanks to|as a result of|drove|produced)\b", re.I)
CONFOUNDER_RE = re.compile(r"\bconfound\w*|\bother (?:factors|changes)|\bcannot (?:be )?attribut\w*|\blimitation", re.I)

BUSINESS_TERM_RE = re.compile(r"\b(?:revenue|leads?|clients?|conversion|followers|subscribers|bookings?|sales|income|enquir(?:y|ies)|inquir(?:y|ies))\b", re.I)
CLINICAL_OUTCOME_RE = re.compile(r"\b(?:patients? (?:improved|got better|recovered)|remission|symptom(?:s)? (?:improv\w*|reduc\w*)|clinical(?:ly)? (?:outcome|effective|improv\w*)|efficacy|response rates?)\b", re.I)

DISCLAIMER_RE = re.compile(
    r"\b(?:not (?:medical|clinical|individual) advice|educational (?:content|purposes|material)|does not (?:replace|substitute)|"
    r"clinician[- ]education|general (?:educational )?information|not a substitute for|does not establish a clinician|"
    r"consult (?:your|a) (?:own )?(?:clinician|doctor|physician|prescriber)|no (?:income|result|outcome)s? (?:is|are) guaranteed|"
    r"nothing here is guaranteed)\b", re.I)
REVIEW_DATE_RE = re.compile(r"\b(?:review(?:ed)? date|evidence review|reviewed on|accessed|as of)\b.{0,30}\b(?:19|20)\d{2}\b", re.I)
AUDIENCE_HEADER_RE = re.compile(r"^\s*(?:[-*]\s*)?\**\s*(?:audience|content kind|type)\s*:?\s*\**\s*:?\s*(.+)$", re.I | re.M)


@dataclass
class Finding:
    severity: str
    check: str
    file: str
    line: int
    text: str
    message: str
    fix: str


def detect_audience(text: str) -> str | None:
    for m in AUDIENCE_HEADER_RE.finditer(text[:3000]):
        value = m.group(1).lower()
        for key in ("patient", "clinician", "general", "business"):
            if key in value:
                return key
    return None


def spoken_lines(text: str) -> list[tuple[int, str, str]]:
    """(line number, section title, text) for every line outside non-spoken sections and code fences."""
    out = []
    section = ""
    skip = False
    fenced = False
    for n, raw in enumerate(text.splitlines(), start=1):
        s = raw.strip()
        if s.startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        head = re.match(r"^\s{0,3}#{1,6}\s+(.*)$", raw)
        if head:
            section = re.sub(r"[*_`]", "", head.group(1)).strip()
            skip = any(section.lower().startswith(k) or k in section.lower() for k in NON_SPOKEN_HEADINGS)
            continue
        if skip or not s:
            continue
        clean = re.sub(r"`[^`]*`", " ", s)
        clean = re.sub(r"^\s*(?:>|[-*+]|\d+[.)])\s*", "", clean)
        clean = re.sub(r"\*\*[^*]{1,40}:\*\*\s*", "", clean)
        out.append((n, section, clean))
    return out


def sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


def check_file(path: Path, audience_override: str | None, mode: str) -> tuple[list[Finding], dict]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    audience = audience_override or detect_audience(text) or "clinician"
    words = len(re.findall(r"\w+", text))
    lines = spoken_lines(text)
    f: list[Finding] = []
    label = str(path)

    def add(sev: str, check: str, line: int, snippet: str, message: str, fix: str) -> None:
        f.append(Finding(sev, check, label, line, snippet.strip()[:240], message, fix))

    has_safety = bool(re.search(r"^\s*#{1,6}\s+SAFETY\b", text, re.M | re.I))
    is_script = bool(re.search(r"^\s*#{1,6}\s+HOOK\b", text, re.M | re.I))
    file_has_confounder = bool(CONFOUNDER_RE.search(text))
    case_mode = mode in ("case-study", "all") or bool(re.search(r"case[- ]study|experiment log|baseline", text[:2000], re.I))

    for n, section, line in lines:
        covered = bool(MARKER_RE.search(line))
        is_clinical_audience = audience in ("clinician", "general")

        # clinical ------------------------------------------------------
        for m in DOSE_RE.finditer(line):
            if covered:
                if not DOSE_QUALIFIER_RE.search(line) and audience == "clinician":
                    add("low", "clinical.dose-no-qualifier", n, line,
                        f"Dose '{m.group(0).strip()}' is cited but stated without a population or source qualifier.",
                        "Say who it applies to and where it comes from: 'in adults, per the current label, checked <date>'.")
                continue
            add("high", "clinical.dose-unmarked", n, line,
                f"Dose or range '{m.group(0).strip()}' with no citation and no [NEEDS VERIFY] marker.",
                "Cite the label/guideline in REFERENCES + FACT-CHECK, or mark `[NEEDS VERIFY: ...]`, or cut the figure.")
            break
        if not covered and CLINICAL_CLAIM_RE.search(line) and not DOSE_RE.search(line):
            add("medium", "clinical.claim-unmarked", n, line,
                "Clinical, medication or integrative claim with no citation or verification marker.",
                "Add the evidence status: cite it, mark `[NEEDS VERIFY: ...]`, or state it as opinion/experience.")
        m = ABSOLUTE_RE.search(line)
        if m:
            add("high", "clinical.absolute-language", n, line,
                f"Absolute clinical language: '{m.group(0)}'.",
                "State the evidence grade and the limits instead. Nothing in this domain is always safe or a cure.")

        # audience -----------------------------------------------------
        if is_clinical_audience:
            m = PATIENT_DIRECTED_RE.search(line)
            if m:
                add("high", "audience.patient-directed", n, line,
                    f"Patient-directed instruction in {audience} material: '{m.group(0)}'.",
                    "Rewrite as clinician-level teaching ('a clinician might consider...'), or move to a separate patient asset with the patient block.")
        if audience == "patient":
            m = INDIVIDUAL_ADVICE_RE.search(line) or PATIENT_DIRECTED_RE.search(line)
            if m:
                add("high", "audience.individual-advice", n, line,
                    f"Individualised advice in patient material: '{m.group(0)}'.",
                    "Patient education is general: 'talk with your clinician about...'. Never tell a reader to change a dose.")
            m = CLINICIAN_DETAIL_RE.search(line)
            if m:
                add("medium", "audience.clinician-detail", n, line,
                    f"Prescriber-level detail in patient material: '{m.group(0)}'.",
                    "Move to the clinician asset; keep patient material at reading grade 6–8 and non-technical.")

        # ai -----------------------------------------------------------
        m = AI_AUTONOMY_RE.search(line)
        if m and not AI_SAFE_RE.search(line[:max(0, m.start())][-60:] + " " + line[m.end():m.end() + 30]):
            add("high", "ai.autonomy", n, line,
                f"AI positioned as the clinical decision-maker: '{m.group(0)}'.",
                "Name the human review step. AI drafts and organises; the clinician diagnoses, prescribes and decides.")

        # privacy ------------------------------------------------------
        if PHI_RE.search(line) or PHI_DOB_RE.search(line):
            add("high", "privacy.phi-pattern", n, line,
                "Looks like identifiable patient information (record number, DOB, patient name field).",
                "Remove or replace with a labelled synthetic value. Record the PHI check in the evidence index.")
        m = UNAPPROVED_TOOL_RE.search(line)
        if m and not UNAPPROVED_SAFE_RE.search(line):
            add("high", "privacy.unapproved-tool", n, line,
                "Recommends putting patient/clinical data into an AI tool with no approval or de-identification condition.",
                "Add the condition: only in a tool approved under your privacy rules (BAA/DPA), or de-identified/synthetic input.")

        # marketing ----------------------------------------------------
        m = GUARANTEE_RE.search(line)
        if m and not EVIDENCE_TAG_RE.search(line):
            add("high", "marketing.guarantee", n, line,
                f"Guaranteed or income-style claim: '{m.group(0)}'.",
                "Remove the guarantee. If it is your own measured result, state it with the measurement method, window and limits.")
        m = SUPERIORITY_RE.search(line)
        if m and not covered:
            add("medium", "marketing.superiority", n, line,
                f"Superiority claim without evidence: '{m.group(0)}'.",
                "Cut it or replace with a specific, evidenced statement of what is different.")
        m = SCARCITY_RE.search(line)
        if m:
            add("medium", "marketing.fake-scarcity", n, line,
                f"Scarcity/urgency framing: '{m.group(0)}'.",
                "Keep only if the deadline or cap is real and enforced; otherwise delete.")
        m = VULNERABILITY_RE.search(line)
        if m:
            add("medium", "marketing.vulnerability", n, line,
                "Fear or distress framing attached to a purchase prompt.",
                "Rewrite around suitability and informed choice; never sell into acute distress.")

        # proof --------------------------------------------------------
        if TESTIMONIAL_RE.search(line) and not CONSENT_TAG_RE.search(line):
            add("medium", "proof.testimonial-no-consent", n, line,
                "Testimonial-style quote without a consent tag.",
                "Add `[consent: name, date]` and confirm professional rules allow testimonials; otherwise remove.")
        if case_mode or mode in ("marketing", "all"):
            m = RESULT_RE.search(line)
            if m and not METRIC_NOTE_RE.search(line):
                add("high", "proof.result-no-metric", n, line,
                    f"Result claim without a metric definition: '{m.group(0).strip()}'.",
                    "Tie it to an experiment-log entry: metric, start value, end value, window, source system, category.")
            m = CAUSAL_RE.search(line)
            if m and RESULT_RE.search(line) and not file_has_confounder:
                add("medium", "proof.causal-no-confounders", n, line,
                    f"Causal attribution ('{m.group(0)}') with no confounders named anywhere in the file.",
                    "Add a limitations/confounders note (season, referrals, price change, other campaigns).")
        if BUSINESS_TERM_RE.search(line) and CLINICAL_OUTCOME_RE.search(line):
            add("high", "proof.category-mix", n, line,
                "Business metric and clinical outcome in the same claim.",
                "Split them. Business growth never proves clinical effectiveness; tag each with its result category.")

    # file-level -----------------------------------------------------------
    if is_script and audience == "clinician" and not has_safety and words > 300:
        add("medium", "clinical.no-safety-section", 1, path.name,
            "Clinician-facing script has no `## SAFETY` section.",
            "Add scope, who it is not for, referral and emergency boundaries, and the clinician-education block.")
    if words > 300 and audience in ("clinician", "patient", "general") and not DISCLAIMER_RE.search(text):
        add("medium", "disclaimer.missing", 1, path.name,
            f"No disclaimer block found in {audience}-facing material of {words} words.",
            "Paste the matching block from the style guide (clinician-education / patient / general-information).")
    if words > 300 and audience == "business" and not re.search(r"guarantee", text, re.I):
        add("low", "disclaimer.missing", 1, path.name,
            "Business material without a no-guaranteed-results statement.",
            "Add the no-guaranteed-results block.")
    if words > 300 and audience == "clinician" and not REVIEW_DATE_RE.search(text):
        add("low", "evidence.review-date-missing", 1, path.name,
            "No evidence review or accessed date found.",
            "Add 'Evidence review date: <date>' in the header or references section.")

    f.sort(key=lambda x: (SEVERITY_ORDER[x.severity], x.line))
    return f, {"file": label, "audience": audience, "words": words, "findings": len(f),
               "by_severity": {s: sum(1 for x in f if x.severity == s) for s in ("high", "medium", "low")}}


def write_markdown(out_dir: Path, summaries: list[dict], findings: list[Finding], config: dict) -> Path:
    lines = [
        "# Claim check", "",
        "Deterministic scan for unmarked clinical claims, audience leakage, AI autonomy, privacy patterns,",
        "marketing guarantees, unevidenced proof and missing disclaimers. It flags; a clinician judges.",
        "A clean run is not clinical review and not a legal opinion.", "",
        f"**Mode:** {config['mode']} · **fail on:** {config['fail_on']} · **audience override:** {config['audience'] or 'auto'}", "",
        "| File | Audience | Words | High | Medium | Low |", "|---|---|---|---|---|---|",
    ]
    for s in summaries:
        lines.append(f"| {Path(s['file']).name} | {s['audience']} | {s['words']} | {s['by_severity']['high']} | "
                     f"{s['by_severity']['medium']} | {s['by_severity']['low']} |")
    lines.append("")
    for sev, title in (("high", "Blocking — fix before publication"), ("medium", "Fix before publication"), ("low", "Tidy")):
        items = [x for x in findings if x.severity == sev]
        if not items:
            continue
        lines += [f"## {title} ({len(items)})", ""]
        for x in items:
            lines += [f"### `{Path(x.file).name}:{x.line}` — {x.check}", "",
                      f"- **Problem:** {x.message}", f"- **Text:** {x.text or '—'}", f"- **Fix:** {x.fix}", ""]
    lines += ["## What this does not check", "",
              "- Whether a cited source actually says what the claim says.",
              "- Whether the clinical content is correct, current or appropriate for the stated jurisdiction.",
              "- Whether a de-identified example is actually de-identified.",
              "- Copied wording — that is `similarity_guard.py`.", ""]
    path = out_dir / "claim_check.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main(argv) -> int:
    p = argparse.ArgumentParser(description="Clinical, privacy, marketing and proof claim scan.")
    p.add_argument("input", help="A markdown/text file or a folder of them")
    p.add_argument("--out", help="Output folder (default <input>/qa or <file-parent>/qa)")
    p.add_argument("--audience", choices=["clinician", "patient", "general", "business"],
                   help="Override the audience detected from the file header")
    p.add_argument("--mode", choices=["content", "case-study", "marketing", "all"], default="content")
    p.add_argument("--fail-on", choices=["high", "medium", "low", "never"], default="high")
    args = p.parse_args(argv)

    root = Path(args.input).expanduser().resolve()
    if not root.exists():
        print(json.dumps({"status": "error", "error": f"Not found: {root}"}))
        return 2
    if root.is_file():
        files = [root]
        default_out = root.parent / "qa"
    else:
        files = sorted(f for f in root.rglob("*") if f.is_file() and f.suffix.lower() in TEXT_EXTS
                       and f.name not in OWN_OUTPUTS and "qa" not in f.parts[len(root.parts):-1])
        default_out = root / "qa"
    if not files:
        print(json.dumps({"status": "error", "error": f"No .md/.txt files under {root}"}))
        return 3
    out_dir = Path(args.out).expanduser().resolve() if args.out else default_out
    out_dir.mkdir(parents=True, exist_ok=True)

    findings: list[Finding] = []
    summaries: list[dict] = []
    for f in files:
        found, summary = check_file(f, args.audience, args.mode)
        findings.extend(found)
        summaries.append(summary)
    findings.sort(key=lambda x: (SEVERITY_ORDER[x.severity], x.file, x.line))

    config = {"mode": args.mode, "fail_on": args.fail_on, "audience": args.audience}
    md = write_markdown(out_dir, summaries, findings, config)
    counts = {s: sum(1 for x in findings if x.severity == s) for s in ("high", "medium", "low")}
    by_check: dict[str, int] = {}
    for x in findings:
        by_check[x.check] = by_check.get(x.check, 0) + 1
    payload = {"status": "ok", "input": str(root), "config": config, "files": summaries,
               "counts": counts, "by_check": by_check, "findings": [asdict(x) for x in findings]}
    js = out_dir / "claim_check.json"
    js.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    blocking = 0 if args.fail_on == "never" else sum(
        1 for x in findings if SEVERITY_ORDER[x.severity] <= SEVERITY_ORDER[args.fail_on])
    print(json.dumps({
        "status": "ok", "verdict": "fail" if blocking else "pass", "json": str(js), "markdown": str(md),
        "files": len(files), "counts": counts, "by_check": by_check, "blocking": blocking,
        "worst": [{"file": Path(x.file).name, "line": x.line, "check": x.check, "text": x.text[:90]} for x in findings[:5]],
        "note": "Flags only. Clinical review by a licensed clinician is still required before publication.",
    }, ensure_ascii=False, indent=2))
    return 1 if blocking else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
