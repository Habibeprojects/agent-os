# Clinical quality and safety

Load whenever content touches diagnosis, medication, integrative interventions, monitoring, or patient communication. This course educates clinicians. It must never become individualised medical advice, and the skill never acts as the prescriber or the final clinical decision-maker.

## Contents

1. Six kinds of content, kept apart
2. Evidence rules
3. Evidence grading for claims
4. Medication-management lesson checklist
5. Integrative-intervention assessment
6. Boundaries: emergency, referral, scope, jurisdiction
7. Standard wording blocks
8. Human clinician review (Gate 4)

## 1. Six kinds of content, kept apart

| Kind | Audience | Where it lives | Disclaimer |
|---|---|---|---|
| Clinician education | licensed clinicians | lessons, workbook | clinician-education block |
| Patient education | patients or the public | separate asset only | patient block, plain language |
| General information | anyone | lead magnets, blog | general-information block |
| Individual diagnosis or treatment | one patient | **never produced by this skill** | — |
| Business coaching | practice owners | business lessons | no-guaranteed-results block |
| AI workflow advice | clinicians and staff | AI lessons, templates | oversight and privacy block |

Every asset states which kind it is in its header. `claim_check.py --audience` checks that patient-directed phrasing ("you should take", "increase your dose") does not appear in clinician or general material, and that clinician-level detail does not appear in patient material.

## 2. Evidence rules

- Do not invent medical claims. If the sources and the user's evidence do not support a statement, it is not made.
- Do not convert an unverified transcript claim into guidance. A course instructor is not a primary source. The chain is: transcript claim → clinical register → verification against guideline, regulator label, peer-reviewed evidence or primary source → only then a taught claim, with the citation.
- Label uncertain or conflicting evidence as such, in the spoken text, not only in a footnote.
- Record the date of the evidence review in the style guide and in each lesson's references section. Mark where guidance is known to change (labels, black-box warnings, supplement regulation, AI vendor terms).
- Prefer current clinical guidelines, regulators, peer-reviewed research and primary sources over any course instructor's unsupported claim. When two credible sources disagree, teach the disagreement.
- Consider jurisdiction, scope of practice and professional role. A statement true for a physician in one country may be outside scope for a nurse practitioner in another. The intake records the audience; the lesson states its assumption.
- Important clinical claims carry a citation or a `[NEEDS VERIFY: ...]` marker. No third option.

## 3. Evidence grading for claims

Use this in the clinical register and in scripts when strength matters:

| Grade | Meaning | How it is spoken |
|---|---|---|
| Guideline-supported | current major guideline or regulator label | "The <guideline> recommends ..." |
| Strong research | systematic review or several adequately powered RCTs | "Several trials show ..." |
| Limited research | small or single trials, observational data, mechanistic rationale | "The evidence is limited: ..." |
| Expert opinion | consensus statements, the user's clinical experience | "In my experience ..." or "Expert opinion suggests ..." |
| Contradicted or unknown | evidence conflicts, or none found | "We don't know", and the plan for uncertainty |

## 4. Medication-management lesson checklist

Use only the fields the lesson needs, but confirm the safety-critical ones were considered and not merely omitted. The module plan records which fields apply.

- Clinical indication and differential diagnosis
- Treatment goals and how success is measured
- Evidence strength for the option taught
- First-line and alternative options
- Contraindications
- Drug interactions, including relevant supplement and food interactions
- Monitoring: baseline and ongoing, what and when
- Adverse effects and how they are discussed
- Risk-benefit discussion and informed consent
- Titration, switching and discontinuation considerations
- Special populations: pregnancy and lactation, older adults, paediatrics, substance use, medical comorbidity
- Safety planning and risk assessment where relevant
- Follow-up interval and documentation
- When specialist consultation or referral is appropriate

The rule for omission: a lesson may leave a field out only if the module plan says why ("pregnancy considerations are covered in M3.L4"). Silent omission of interactions, contraindications, monitoring or special populations fails Gate 4.

## 5. Integrative-intervention assessment

For every supplement, lifestyle, nutritional or mind-body intervention taught, the lesson or worksheet covers:

| Field | Question |
|---|---|
| Definition | what the intervention is, exactly (form, preparation, standardisation) |
| Intended use | which presentation, adjunct or alternative, at which point in care |
| Evidence quality | grade from §3, with citations |
| Strength and limits | effect size, populations studied, duration, what the studies did not test |
| Contraindications | who should not use it |
| Interactions | with medications, other supplements, conditions; serotonergic, CYP, bleeding, sedation, thyroid, and others as relevant |
| Dosing claims | any dose stated is `[NEEDS VERIFY]` until checked against the primary source; ranges are spoken with their population |
| Product quality | regulation status, third-party testing, contamination and variability risks |
| Laboratory considerations | baseline and monitoring labs where relevant |
| Cost and accessibility | realistic cost; what it means for adherence and equity |
| Patient preferences | how the choice is shared |
| Scope of practice | who may recommend, prescribe or monitor it in the stated jurisdiction |
| Do-not-delay rule | situations where conventional treatment or urgent care must not be delayed for an integrative option |

The integrative-intervention evidence worksheet in `output-templates.md` §6 is this table as a fill-in.

## 6. Boundaries: emergency, referral, scope, jurisdiction

Every clinical lesson and asset states, in its SAFETY section:

- The lesson teaches a general approach for clinicians; it is not guidance for any individual patient.
- Emergency boundary: acute risk, medical emergency, mental-health emergency → the local emergency pathway; the course does not cover emergency management.
- Referral boundary: when to consult a specialist, pharmacist, or the prescribing clinician.
- Scope boundary: the professional role and jurisdiction assumed; the learner applies their own scope and local rules.
- Change boundary: guidance changes; the evidence review date; check current sources before applying.

## 7. Standard wording blocks

Keep these in the style guide and paste them; adapt the audience line only.

**Clinician-education block**
> This lesson is educational content for licensed clinicians. It describes general approaches and evidence as of <review date>. It is not medical advice for any individual, does not replace clinical judgement, current guidelines, or product labelling, and does not establish a clinician–patient relationship. Apply it within your own scope of practice and local regulations. It does not cover emergency management; follow your local emergency pathway for acute risk.

**Patient-education block**
> This material is general information, not medical advice for you. Do not start, stop or change any medication or supplement based on it. Talk with your own clinician, who knows your history. If you are in crisis or think you may be in danger, contact your local emergency services or crisis line now.

**General-information block**
> General educational information as of <date>. Not medical, legal or financial advice. Clinicians should verify current guidelines and product labelling; readers should consult their own clinician.

**No-guaranteed-results block**
> Business and practice-building strategies described here are examples of what has been tried and, where stated, what was measured. Results depend on your market, credentials, effort and compliance obligations. No income, patient-acquisition or outcome is guaranteed.

## 8. Human clinician review (Gate 4)

Nothing clinical is published without review by a licensed clinician (usually the user, or the reviewer named in the brief). The QA report lists every clinical, medication and integrative claim with its evidence status and citation so the reviewer can work from one list. Gate 4 passes when: every important claim is cited or marked; conflicts and uncertainty are disclosed; safety boundaries are present; no patient-specific advice appears; special populations were considered; and the reviewer has signed the list with a date. The skill records the sign-off in `project.json`; it never signs on the reviewer's behalf.
