"""Run every deterministic check and assemble the seven-gate QA report.

Gates (references/qa-checklists.md): 1 source coverage · 2 relevance · 3 originality ·
4 clinical accuracy · 5 ethical AI and privacy · 6 teaching quality · 7 product quality.
Each gate gets an automated result (from the sibling scripts, run with the same
interpreter) and a list of manual items that stay open until a human closes them.
The report never marks a gate passed on automation alone where judgement is required.

Inputs are discovered under the build folder by default:
  build/coverage_ledger.{md,json}   build/source_ledger.{md,json}   build/script/
  build/voice_profile.json          build/assets/  build/lead-magnet/  build/case-study/
Sources for the similarity guard: --sources (default <build>/../sources/transcripts).

Usage:
    python qa_report.py build
    python qa_report.py build --sources sources/transcripts --scripts build/script --strict
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent


def run(script: str, args: list[str], timeout: int = 600) -> tuple[int, dict | None, str]:
    cmd = [sys.executable, str(HERE / script), *args]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace")
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 99, None, str(exc)
    out = proc.stdout.strip()
    data = None
    if out:
        try:
            data = json.loads(out)
        except json.JSONDecodeError:
            # some scripts print a summary line first; take the last JSON object
            idx = out.rfind("\n{")
            try:
                data = json.loads(out[idx + 1:]) if idx >= 0 else None
            except json.JSONDecodeError:
                data = None
    return proc.returncode, data, (proc.stderr or "").strip()[-600:]


def first_existing(*paths: Path) -> Path | None:
    for p in paths:
        if p and p.exists():
            return p
    return None


def main(argv) -> int:
    ap = argparse.ArgumentParser(description="Assemble the seven-gate QA report.")
    ap.add_argument("build")
    ap.add_argument("--scripts", help="Lesson script folder (default build/script)")
    ap.add_argument("--sources", help="Source transcripts for the similarity guard (default build/../sources/transcripts)")
    ap.add_argument("--profile", help="voice_profile.json (default build/voice_profile.json)")
    ap.add_argument("--assets", nargs="*", help="Asset folders to claim-check (default build/assets build/lead-magnet)")
    ap.add_argument("--case-study", help="Case-study folder (default build/case-study)")
    ap.add_argument("--strict", action="store_true", help="Exit 1 if any automated gate failed")
    args = ap.parse_args(argv)

    build = Path(args.build).expanduser().resolve()
    if not build.is_dir():
        print(json.dumps({"status": "error", "error": f"Not a folder: {build}"}))
        return 2
    qa = build / "qa"
    qa.mkdir(parents=True, exist_ok=True)

    scripts = Path(args.scripts).resolve() if args.scripts else build / "script"
    sources = Path(args.sources).resolve() if args.sources else build.parent / "sources" / "transcripts"
    profile = Path(args.profile).resolve() if args.profile else build / "voice_profile.json"
    assets = [Path(a).resolve() for a in args.assets] if args.assets else [build / "assets", build / "lead-magnet"]
    case_dir = Path(args.case_study).resolve() if args.case_study else build / "case-study"

    gates: dict[str, dict] = {}
    raw: dict[str, dict | None] = {}

    def gate(n: str, name: str, automated: str, status: str, manual: list[str]) -> None:
        gates[n] = {"gate": name, "automated": automated, "status": status, "manual_open": manual}

    # Gate 1 — coverage --------------------------------------------------
    cov = first_existing(build / "coverage_ledger.md", build / "coverage_ledger.json")
    if cov:
        code, data, err = run("source_ledger.py", ["validate", str(cov)])
        raw["coverage"] = data
        if data:
            st = data.get("stats", {}).get("by_status", {})
            auto = f"validate: {data['status']} · {data.get('problem_count', 0)} problems · {st}"
            status = "pass" if data["status"] == "ok" else "fail"
        else:
            auto, status = f"could not run: {err or code}", "error"
    else:
        auto, status = "no coverage ledger found (run source_ledger.py inventory)", "missing"
    gate("1", "Source coverage", auto, status,
         ["skipped/unreadable rows reported to the user", "missing context (files referenced but not supplied) reported"])

    # Gate 2 — relevance --------------------------------------------------
    led = first_existing(build / "source_ledger.md", build / "source_ledger.json")
    if led:
        code, data, err = run("source_ledger.py", ["validate", str(led)])
        raw["source_ledger"] = data
        if data:
            st = data.get("stats", {})
            auto = (f"validate: {data['status']} · {data.get('problem_count', 0)} problems · relevance "
                    f"{st.get('by_relevance')} · evidence {st.get('by_evidence')} · risk {st.get('by_risk')}")
            status = "pass" if data["status"] == "ok" else "fail"
        else:
            auto, status = f"could not run: {err or code}", "error"
    else:
        auto, status = "no source ledger found (run source_ledger.py from-bank)", "missing"
    gate("2", "Relevance", auto, status,
         ["low-value material excluded, not carried because it was in the source",
          "important gaps identified and assigned", "depth matches the audience's role and experience"])

    # Gate 3 — originality ------------------------------------------------
    if scripts.exists() and sources.exists():
        code, data, err = run("similarity_guard.py", [str(scripts), "--sources", str(sources), "--out", str(qa)])
        raw["similarity"] = data
        if data and data.get("status") == "ok":
            auto = (f"similarity_guard: {data['verdict']} · {data.get('flagged_passages', 0)} flagged · "
                    f"max overlap {data.get('max_overlap_pct', 0)}%")
            status = {"pass": "pass", "warn": "review", "fail": "fail"}.get(data["verdict"], "error")
        else:
            auto, status = f"could not run: {(data or {}).get('error') or err or code}", "error"
    else:
        auto, status = f"skipped (scripts: {scripts.exists()}, sources: {sources.exists()})", "missing"
    gate("3", "Originality", auto, status,
         ["structure comparison against each source with independent reasons for shared sequences",
          "framework/name/diagram audit: own / attributed / permission-needed",
          "originality matrix: no lesson with an empty 'user's perspective' column"])

    # Gate 4 + 5 — claim check on scripts ---------------------------------
    clin_auto, clin_status, priv_auto, priv_status = "no scripts folder", "missing", "no scripts folder", "missing"
    if scripts.exists():
        code, data, err = run("claim_check.py", [str(scripts), "--out", str(qa), "--mode", "all", "--fail-on", "never"])
        raw["claim_check_scripts"] = data
        if data and data.get("status") == "ok":
            bc = data.get("by_check", {})
            clinical = {k: v for k, v in bc.items() if k.startswith(("clinical.", "audience.", "evidence.", "disclaimer."))}
            privacy = {k: v for k, v in bc.items() if k.startswith(("ai.", "privacy.", "marketing.", "proof."))}
            clin_auto = f"claim_check (scripts): {clinical or 'clean'}"
            priv_auto = f"claim_check (scripts): {privacy or 'clean'}"
            high_clin = sum(v for k, v in clinical.items() if k in ("clinical.dose-unmarked", "clinical.absolute-language", "audience.patient-directed", "audience.individual-advice"))
            high_priv = sum(v for k, v in privacy.items() if k in ("ai.autonomy", "privacy.phi-pattern", "privacy.unapproved-tool", "marketing.guarantee", "proof.category-mix", "proof.result-no-metric"))
            clin_status = "fail" if high_clin else ("review" if clinical else "pass")
            priv_status = "fail" if high_priv else ("review" if privacy else "pass")
        else:
            clin_auto = priv_auto = f"could not run: {(data or {}).get('error') or err or code}"
            clin_status = priv_status = "error"
    gate("4", "Clinical accuracy", clin_auto, clin_status,
         ["every important claim cited or marked, checked by reading",
          "conflicts and uncertainty disclosed in the spoken text",
          "medication checklist fields considered; omissions explained in module plans",
          "special populations considered", "evidence review date recorded",
          "human clinician review signed with a date (project_tracker.py signoff clinical) — the skill never signs"])
    gate("5", "Ethical AI and privacy", priv_auto, priv_status,
         ["vendor checks stated for every tool class recommended",
          "human review named as a step in every clinical-adjacent workflow",
          "administrative automation and clinical judgement separated in every AI lesson",
          "jurisdiction advertising and board rules named for the user to confirm"])

    # Gate 6 — teaching quality ------------------------------------------
    parts = []
    status6 = "missing"
    if scripts.exists():
        code, data, err = run("script_lint.py", [str(scripts), "--out", str(qa), "--fail-on", "never"])
        raw["script_lint"] = data
        if data and data.get("status") == "ok":
            fc = data.get("findings", {})
            parts.append(f"script_lint: high {fc.get('high', 0)} · medium {fc.get('medium', 0)} · low {fc.get('low', 0)} · "
                         f"gaps {data.get('gaps', 0)} · verify {data.get('needs_verify', 0)}")
            status6 = "fail" if fc.get("high") else ("review" if fc.get("medium") else "pass")
        else:
            parts.append(f"script_lint could not run: {(data or {}).get('error') or err or code}")
            status6 = "error"
        if profile.exists():
            code, data, err = run("voice_lint.py", [str(scripts), "--profile", str(profile), "--out", str(qa)])
            raw["voice_lint"] = data
            if data and data.get("status") == "ok":
                parts.append(f"voice_lint: {data['score']}/100 ({data['verdict']}; profile {data.get('profile_confidence')})")
                if data["score"] < 70 and status6 != "fail":
                    status6 = "review"
            else:
                parts.append(f"voice_lint could not run: {(data or {}).get('error') or err or code}")
        else:
            parts.append("voice_lint skipped: no voice_profile.json (ask for a 200-word sample)")
    gate("6", "Teaching quality", " · ".join(parts) or "no scripts folder", status6,
         ["objectives observable and matched by each recap", "sequence follows course-architecture.md §6",
          "exercises produce a deliverable", "no unnecessary repetition across lessons",
          "the user has read one lesson aloud"])

    # Gate 7 — product quality -------------------------------------------
    parts = []
    status7 = "missing"
    built = []
    for folder in assets:
        if not folder.exists():
            continue
        html = list(folder.rglob("*.html"))
        pdf = list(folder.rglob("*.pdf"))
        built.append(f"{folder.name}: {len(html)} html, {len(pdf)} pdf"
                     + (f" (smallest pdf {min(p.stat().st_size for p in pdf):,} bytes)" if pdf else ""))
        code, data, err = run("claim_check.py", [str(folder), "--out", str(qa / f"claim_{folder.name}"), "--mode", "all", "--fail-on", "never"])
        raw[f"claim_check_{folder.name}"] = data
        if data and data.get("status") == "ok":
            c = data.get("counts", {})
            parts.append(f"claim_check ({folder.name}): high {c.get('high', 0)} · medium {c.get('medium', 0)} · low {c.get('low', 0)}")
            worst = "fail" if c.get("high") else ("review" if c.get("medium") else "pass")
            order = {"fail": 0, "review": 1, "pass": 2, "missing": 3}
            status7 = worst if order.get(worst, 3) < order.get(status7, 3) else status7
        elif data is None and code == 3:
            parts.append(f"claim_check ({folder.name}): no markdown files")
        else:
            parts.append(f"claim_check ({folder.name}) could not run: {(data or {}).get('error') or err or code}")
    if case_dir.exists():
        code, data, err = run("claim_check.py", [str(case_dir), "--out", str(qa / "claim_case-study"), "--mode", "case-study", "--fail-on", "never"])
        raw["claim_check_case_study"] = data
        if data and data.get("status") == "ok":
            c = data.get("counts", {})
            parts.append(f"claim_check (case-study): high {c.get('high', 0)} · medium {c.get('medium', 0)}")
            if c.get("high"):
                status7 = "fail"
    auto7 = " · ".join(built + parts) or "no asset, lead-magnet or case-study folders found"
    gate("7", "Product quality", auto7, status7,
         ["lead magnet delivers a real quick win in the first screen", "worksheets functional",
          "PDF page one and worksheet page opened and checked; page breaks clean",
          "single relevant CTA; disclaimer and references visible"])

    # report ---------------------------------------------------------------
    lines = [f"# QA report — {build.parent.name}  {date.today().isoformat()}", "",
             "Automated results come from the sibling scripts; manual items stay open until a human closes",
             "them. A gate is not passed while a manual item is open, whatever the automation says.", "",
             "| Gate | Automated result | Status | Manual items open |", "|---|---|---|---|"]
    for n in sorted(gates):
        g = gates[n]
        lines.append(f"| {n} {g['gate']} | {g['automated'].replace('|', '/')} | **{g['status']}** | {len(g['manual_open'])} |")
    lines += ["", "## Manual items by gate", ""]
    for n in sorted(gates):
        g = gates[n]
        lines += [f"### Gate {n} — {g['gate']}", ""] + [f"- [ ] {m}" for m in g["manual_open"]] + [""]
    lines += ["## Items requiring the clinician's review before publication", "",
              "- [ ] Clinical claim list (evidence-report.md) reviewed and signed with a date",
              "- [ ] Every dose, interaction and contraindication statement verified against its source",
              "- [ ] Audience separation confirmed (clinician / patient / general / business files)",
              "- [ ] AI workflow templates: PHI rule, vendor checks, review step present",
              "", "## Assumptions still open", "", "- (copy from build/brief.md)", "",
              "## Files delivered", "", "- (list)", "", "## What was deliberately dropped, and why", "", "- (from the coverage ledger)", ""]
    md = qa / "qa-report.md"
    md.write_text("\n".join(lines), encoding="utf-8")
    js = qa / "qa-report.json"
    js.write_text(json.dumps({"status": "ok", "build": str(build), "date": date.today().isoformat(),
                              "gates": gates, "raw": raw}, ensure_ascii=False, indent=2), encoding="utf-8")

    failed = [n for n, g in gates.items() if g["status"] in ("fail", "error")]
    print(json.dumps({
        "status": "ok", "report": str(md), "json": str(js),
        "gates": {n: g["status"] for n, g in gates.items()},
        "failed_or_error": failed,
        "next": "Open qa-report.md; fix fails; close manual items; get the clinical sign-off recorded before publication.",
    }, ensure_ascii=False, indent=2))
    return 1 if (args.strict and failed) else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
