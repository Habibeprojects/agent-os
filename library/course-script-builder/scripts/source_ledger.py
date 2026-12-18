"""Source inventory, coverage ledger, and claim-level source ledger.

Gate 1 of the skill is "nothing was skipped silently". This makes it checkable:

  inventory   walk a sources folder, list every file with size, type, word count
              and content hash; flag empty, unreadable and duplicate files; read
              transcript_manifest.json so failed transcriptions appear too; write
              source_inventory.{json,md} and a coverage_ledger.{json,md} with
              every row at `todo`.
  from-bank   seed source_ledger.{json,md} from extract_value.py's value_bank.json
              with the judgement columns left for the human pass.
  validate    check a coverage ledger (no `todo`, every `skipped` has a reason) or
              a source ledger (category / relevance / evidence_status / planned_use
              / originality_risk filled; `high` risk has a mitigation;
              `needs-verification` rows headed for a script name what to verify).
              Reads the .json or the markdown table.

Standard library only. PDFs, DOCX and PPTX are inventoried and marked
`needs-manual-read` (this script does not extract their text); they still need
a coverage row. Exit 1 on validation failure, 2 on bad input.

Usage:
    python source_ledger.py inventory <sources-folder> --out build
    python source_ledger.py from-bank build/value_bank.json --out build
    python source_ledger.py validate build/coverage_ledger.md
    python source_ledger.py validate build/source_ledger.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path

TEXT_EXTS = {".md", ".txt", ".srt", ".vtt", ".html", ".htm", ".csv", ".json"}
MANUAL_EXTS = {".pdf", ".docx", ".pptx", ".doc", ".ppt", ".xlsx", ".epub"}
MEDIA_EXTS = {".mp4", ".mkv", ".mov", ".avi", ".webm", ".m4v", ".ts", ".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"}
OWN_OUTPUTS = {
    "value_bank.md", "value_bank.json", "course_digest.md", "source_inventory.md",
    "source_inventory.json", "coverage_ledger.md", "coverage_ledger.json",
    "source_ledger.md", "source_ledger.json", "consensus.md", "consensus.json",
}

COVERAGE_STATUSES = {"todo", "processed", "skimmed", "duplicate", "unreadable", "skipped"}
RELEVANCE = {"core", "supporting", "bonus", "unused"}
EVIDENCE = {"verified", "source-opinion", "user-experience", "ai-suggestion", "needs-verification", "contradicted"}
RISK = {"low", "medium", "high"}
CATEGORIES = {
    "concept", "framework", "mechanic", "teaching_method", "example", "story", "exercise",
    "objection", "clinical_claim", "medication_claim", "integrative_claim", "ai_tactic",
    "business_tactic", "number", "tool", "anti_pattern", "hype", "low_value",
    # machine types from extract_value.py, accepted as-is
    "exact_input", "conditional", "failure",
}


# ---------------------------------------------------------------------------
# inventory
# ---------------------------------------------------------------------------

@dataclass
class Item:
    file: str
    path: str
    ext: str
    kind: str
    bytes: int
    words: int | None
    sha256: str
    text_hash: str | None
    readable: str          # yes | empty | needs-manual-read | unreadable | media
    duplicate_of: str | None
    note: str
    status: str = "todo"
    reason: str = ""
    destination: str = ""


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def read_text(path: Path) -> str | None:
    for enc in ("utf-8", "utf-16", "cp1252"):
        try:
            return path.read_text(encoding=enc)
        except (UnicodeDecodeError, OSError):
            continue
    return None


def transcript_body(text: str, ext: str) -> str:
    if ext in (".srt", ".vtt"):
        lines = []
        for line in text.splitlines():
            s = line.strip()
            if not s or re.fullmatch(r"\d+", s) or "-->" in s or s.upper() == "WEBVTT":
                continue
            lines.append(s)
        return " ".join(lines)
    if ext in (".html", ".htm"):
        text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", text, flags=re.S | re.I)
        return re.sub(r"<[^>]+>", " ", text)
    m = re.search(r"## Full transcript\n\n(.*?)(\n\n## |\Z)", text, flags=re.S)
    return m.group(1) if m else text


def normalized_hash(body: str) -> str:
    norm = re.sub(r"[^a-z0-9 ]+", " ", body.lower())
    norm = re.sub(r"\s+", " ", norm).strip()
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:16] if norm else ""


def classify(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in MEDIA_EXTS:
        return "media"
    if ext in IMAGE_EXTS:
        return "image"
    if ext in MANUAL_EXTS:
        return "document"
    if ext in (".srt", ".vtt"):
        return "captions"
    if ext == ".md" or ext == ".txt":
        return "transcript-or-notes"
    if ext in (".html", ".htm"):
        return "html-export"
    if ext == ".json":
        return "data"
    return "other"


def inventory(root: Path) -> list[Item]:
    files = sorted(f for f in root.rglob("*") if f.is_file() and f.name not in OWN_OUTPUTS)
    items: list[Item] = []
    by_sha: dict[str, str] = {}
    by_text: dict[str, str] = {}
    for f in files:
        rel = str(f.relative_to(root))
        ext = f.suffix.lower()
        size = f.stat().st_size
        sha = sha256_of(f) if size else "empty"
        kind = classify(f)
        words = None
        text_hash = None
        note = ""
        if size == 0:
            readable = "empty"
            note = "empty file (0 bytes)"
        elif kind in ("media",):
            readable = "media"
            note = "transcribe with course_transcript_tool.py"
        elif kind == "image":
            readable = "needs-manual-read"
            note = "image: read visually; slides or diagrams may carry frameworks"
        elif kind == "document":
            readable = "needs-manual-read"
            note = "PDF/Office: open with the Read tool; this script does not extract its text"
        elif ext in TEXT_EXTS:
            text = read_text(f)
            if text is None:
                readable = "unreadable"
                note = "could not decode as utf-8/utf-16/cp1252"
            else:
                body = transcript_body(text, ext)
                words = len(re.findall(r"[A-Za-z0-9][\w'-]*", body))
                text_hash = normalized_hash(body)
                readable = "yes" if words else "empty"
                if not words:
                    note = "decodes but carries no words (page shell? empty transcript?)"
        else:
            readable = "unreadable"
            note = "unknown file type"

        dup = None
        if sha != "empty":
            if sha in by_sha:
                dup = by_sha[sha]
            else:
                by_sha[sha] = rel
        if dup is None and text_hash:
            if text_hash in by_text:
                dup = by_text[text_hash]
                note = (note + " " if note else "") + "same text as another file (e.g. .md and .srt of one lesson)"
            else:
                by_text[text_hash] = rel

        items.append(Item(
            file=rel, path=str(f), ext=ext, kind=kind, bytes=size, words=words, sha256=sha,
            text_hash=text_hash, readable=readable, duplicate_of=dup, note=note,
            status="duplicate" if dup else ("unreadable" if readable in ("unreadable", "empty") else "todo"),
            reason=(f"duplicate of {dup}" if dup else (note if readable in ("unreadable", "empty") else "")),
        ))

    # failed transcriptions from a manifest, if one is present anywhere under root
    for manifest in root.rglob("transcript_manifest.json"):
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        for res in data.get("results", []):
            if res.get("status") != "ok":
                src = Path(res.get("source", "?"))
                items.append(Item(
                    file=f"[failed transcription] {src.name}", path=str(src), ext=src.suffix.lower(),
                    kind="media", bytes=0, words=None, sha256="n/a", text_hash=None,
                    readable="unreadable", duplicate_of=None,
                    note=f"transcription failed: {res.get('error')}", status="unreadable",
                    reason=f"transcription failed: {res.get('error')}",
                ))
    return items


def write_inventory(out_dir: Path, root: Path, items: list[Item]) -> dict:
    counts = {
        "files": len(items),
        "readable": sum(1 for i in items if i.readable == "yes"),
        "needs_manual_read": sum(1 for i in items if i.readable == "needs-manual-read"),
        "media": sum(1 for i in items if i.readable == "media"),
        "empty": sum(1 for i in items if i.readable == "empty"),
        "unreadable": sum(1 for i in items if i.readable == "unreadable"),
        "duplicates": sum(1 for i in items if i.duplicate_of),
        "words": sum(i.words or 0 for i in items),
    }
    payload = {"status": "ok", "root": str(root), "counts": counts, "items": [asdict(i) for i in items]}
    (out_dir / "source_inventory.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        f"# Source inventory — {root.name}", "",
        f"{counts['files']} files · {counts['readable']} readable text · {counts['needs_manual_read']} need a manual read "
        f"(PDF/Office/image) · {counts['media']} media · {counts['empty']} empty · {counts['unreadable']} unreadable · "
        f"{counts['duplicates']} duplicates · {counts['words']:,} words", "",
        "Every row below must end up with a coverage status. Empty, unreadable and duplicate rows are",
        "pre-filled; report them to the user rather than leaving them here.", "",
        "| File | Kind | Bytes | Words | Readable | Duplicate of | Note |", "|---|---|---|---|---|---|---|",
    ]
    for i in items:
        lines.append(f"| {i.file} | {i.kind} | {i.bytes:,} | {i.words if i.words is not None else '—'} | "
                     f"{i.readable} | {i.duplicate_of or ''} | {i.note.replace('|', '/')} |")
    lines.append("")
    (out_dir / "source_inventory.md").write_text("\n".join(lines), encoding="utf-8")

    ledger = {"status": "ok", "kind": "coverage_ledger", "root": str(root),
              "rows": [{"file": i.file, "words": i.words, "status": i.status, "reason": i.reason,
                        "destination": i.destination} for i in items]}
    (out_dir / "coverage_ledger.json").write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")
    md = [
        "# Coverage ledger", "",
        "Statuses: `processed` · `skimmed` · `duplicate` · `unreadable` · `skipped` (reason required). ",
        "`todo` rows fail validation. Edit this table by hand, then run `source_ledger.py validate coverage_ledger.md`.", "",
        "| File | Words | Status | Reason | Destination |", "|---|---|---|---|---|",
    ]
    for i in items:
        md.append(f"| {i.file} | {i.words if i.words is not None else '—'} | {i.status} | {i.reason.replace('|', '/')} | {i.destination} |")
    md.append("")
    (out_dir / "coverage_ledger.md").write_text("\n".join(md), encoding="utf-8")
    return counts


# ---------------------------------------------------------------------------
# source ledger from a value bank
# ---------------------------------------------------------------------------

LEDGER_COLUMNS = ["id", "source_file", "module", "lesson", "locator", "claim", "category", "relevance",
                  "evidence_status", "planned_use", "originality_risk", "verification_required", "notes"]


def from_bank(bank_path: Path, out_dir: Path) -> dict:
    data = json.loads(bank_path.read_text(encoding="utf-8", errors="ignore"))
    cands = data.get("candidates", []) if isinstance(data, dict) else data
    rows = []
    for n, c in enumerate(cands, start=1):
        text = re.sub(r"\s+", " ", str(c.get("text", ""))).strip()
        if not text:
            continue
        rows.append({
            "id": f"S{n:04d}",
            "source_file": c.get("source") or c.get("lesson", ""),
            "module": "",
            "lesson": c.get("lesson", ""),
            "locator": c.get("timestamp", ""),
            "claim": f"SOURCE-VERBATIM: \"{text}\"",
            "category": c.get("type", ""),
            "relevance": "core" if c.get("goal_hit") else "",
            "evidence_status": "needs-verification" if c.get("type") in ("number", "hype") else "",
            "planned_use": "",
            "originality_risk": "high" if c.get("type") in ("story", "framework") else "",
            "verification_required": "",
            "notes": "",
        })
    payload = {"status": "ok", "kind": "source_ledger", "source": str(bank_path), "rows": rows}
    (out_dir / "source_ledger.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    md = [
        "# Source ledger", "",
        "Seeded from the machine pass. The claim column holds the source's words, quarantined as",
        "SOURCE-VERBATIM; rewrite it into the general principle during the human pass. Fill category,",
        "relevance, evidence_status, planned_use, originality_risk, verification_required. Run",
        "`source_ledger.py validate source_ledger.md` when done.", "",
        "| " + " | ".join(LEDGER_COLUMNS) + " |", "|" + "---|" * len(LEDGER_COLUMNS),
    ]
    for r in rows:
        md.append("| " + " | ".join(str(r[c]).replace("|", "/") for c in LEDGER_COLUMNS) + " |")
    md.append("")
    (out_dir / "source_ledger.md").write_text("\n".join(md), encoding="utf-8")
    return {"rows": len(rows)}


# ---------------------------------------------------------------------------
# validate
# ---------------------------------------------------------------------------

def parse_md_table(path: Path) -> list[dict]:
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    rows: list[dict] = []
    header: list[str] | None = None
    for i, line in enumerate(lines):
        s = line.strip()
        if not s.startswith("|"):
            header = None
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if header is None:
            if i + 1 < len(lines) and re.match(r"^\s*\|?[\s:|-]+\|[\s:|-]*$", lines[i + 1]):
                header = [re.sub(r"[`*]", "", c).strip().lower().replace(" ", "_") for c in cells]
            continue
        if re.match(r"^\|?[\s:|-]+\|[\s:|-]*$", s):
            continue
        row = {header[k]: (cells[k] if k < len(cells) else "") for k in range(len(header))}
        rows.append(row)
    return rows


def load_rows(path: Path) -> tuple[str, list[dict]]:
    if path.suffix.lower() == ".json":
        data = json.loads(path.read_text(encoding="utf-8", errors="ignore"))
        rows = data.get("rows", []) if isinstance(data, dict) else data
        kind = data.get("kind", "") if isinstance(data, dict) else ""
    else:
        rows = parse_md_table(path)
        kind = ""
    if not kind:
        keys = set(rows[0].keys()) if rows else set()
        kind = "source_ledger" if "category" in keys or "originality_risk" in keys else "coverage_ledger"
    return kind, rows


def clean(value: str) -> str:
    return re.sub(r"[`*]", "", str(value or "")).strip().lower()


def validate(path: Path) -> dict:
    kind, rows = load_rows(path)
    problems: list[dict] = []
    stats: dict = {"kind": kind, "rows": len(rows)}

    if kind == "coverage_ledger":
        counts: dict[str, int] = {}
        for n, r in enumerate(rows, start=1):
            status = clean(r.get("status"))
            counts[status] = counts.get(status, 0) + 1
            label = r.get("file") or f"row {n}"
            if status not in COVERAGE_STATUSES:
                problems.append({"row": label, "problem": f"unknown status '{status}'"})
            if status == "todo":
                problems.append({"row": label, "problem": "still todo — process it or mark skipped with a reason"})
            if status in ("skipped", "unreadable", "duplicate") and not clean(r.get("reason")):
                problems.append({"row": label, "problem": f"'{status}' without a reason"})
            if status in ("processed", "skimmed") and not clean(r.get("destination")) and status == "processed":
                problems.append({"row": label, "problem": "processed but no destination (module/lesson/asset/unused)"})
        stats["by_status"] = counts
    else:
        risk_counts: dict[str, int] = {}
        relevance_counts: dict[str, int] = {}
        evidence_counts: dict[str, int] = {}
        for n, r in enumerate(rows, start=1):
            label = r.get("id") or f"row {n}"
            cat = clean(r.get("category"))
            rel = clean(r.get("relevance"))
            ev = clean(r.get("evidence_status"))
            use = clean(r.get("planned_use"))
            risk = clean(r.get("originality_risk"))
            ver = clean(r.get("verification_required"))
            notes = clean(r.get("notes")) + " " + clean(r.get("mitigation"))
            risk_counts[risk] = risk_counts.get(risk, 0) + 1
            relevance_counts[rel] = relevance_counts.get(rel, 0) + 1
            evidence_counts[ev] = evidence_counts.get(ev, 0) + 1
            if cat and cat not in CATEGORIES:
                problems.append({"row": label, "problem": f"unknown category '{cat}'"})
            for field, value, allowed in (("category", cat, None), ("relevance", rel, RELEVANCE),
                                          ("evidence_status", ev, EVIDENCE), ("planned_use", use, None),
                                          ("originality_risk", risk, RISK)):
                if not value:
                    problems.append({"row": label, "problem": f"{field} is empty"})
                elif allowed and value not in allowed:
                    problems.append({"row": label, "problem": f"{field} '{value}' not in {sorted(allowed)}"})
            if risk == "high" and not re.search(r"mitigat|attribut|permission|renam|restructur|drop|general principle|own", notes):
                problems.append({"row": label, "problem": "originality_risk high without a mitigation in notes "
                                                          "(rename/restructure/attribute/permission/drop)"})
            if ev == "needs-verification" and use and use not in ("unused", "dropped") and not use.startswith("dropped") and not ver:
                problems.append({"row": label, "problem": "needs-verification and planned for use, but verification_required is empty"})
            if "source-verbatim" in clean(r.get("claim")) and use and use not in ("unused",) and not use.startswith("dropped"):
                problems.append({"row": label, "problem": "claim still SOURCE-VERBATIM but planned for use — rewrite as the general principle"})
        stats["by_risk"] = risk_counts
        stats["by_relevance"] = relevance_counts
        stats["by_evidence"] = evidence_counts

    return {"status": "ok" if not problems else "fail", "path": str(path), "stats": stats,
            "problem_count": len(problems), "problems": problems[:200]}


# ---------------------------------------------------------------------------

def main(argv) -> int:
    p = argparse.ArgumentParser(description="Source inventory, coverage ledger and source ledger (Gate 1).")
    subs = p.add_subparsers(dest="command", required=True)

    a = subs.add_parser("inventory", help="Inventory every file under a sources folder")
    a.add_argument("root")
    a.add_argument("--out", help="Output folder (default <root>/../build)")

    b = subs.add_parser("from-bank", help="Seed a source ledger from value_bank.json")
    b.add_argument("bank")
    b.add_argument("--out", help="Output folder (default: the bank's folder)")

    c = subs.add_parser("validate", help="Validate a coverage or source ledger (.json or .md)")
    c.add_argument("ledger")

    args = p.parse_args(argv)

    if args.command == "inventory":
        root = Path(args.root).expanduser().resolve()
        if not root.is_dir():
            print(json.dumps({"status": "error", "error": f"Not a folder: {root}"}))
            return 2
        out = Path(args.out).expanduser().resolve() if args.out else root.parent / "build"
        out.mkdir(parents=True, exist_ok=True)
        items = inventory(root)
        if not items:
            print(json.dumps({"status": "error", "error": f"No files under {root}"}))
            return 2
        counts = write_inventory(out, root, items)
        print(json.dumps({
            "status": "ok", "root": str(root), "out": str(out), "counts": counts,
            "inventory": str(out / "source_inventory.md"), "coverage_ledger": str(out / "coverage_ledger.md"),
            "report_to_user": [f"{i.file}: {i.reason}" for i in items if i.status in ("unreadable", "duplicate")][:40],
            "next": "Process every todo row; mark skipped rows with a reason; then `validate coverage_ledger.md`.",
        }, ensure_ascii=False, indent=2))
        return 0

    if args.command == "from-bank":
        bank = Path(args.bank).expanduser().resolve()
        if not bank.is_file():
            print(json.dumps({"status": "error", "error": f"Not found: {bank}"}))
            return 2
        out = Path(args.out).expanduser().resolve() if args.out else bank.parent
        out.mkdir(parents=True, exist_ok=True)
        info = from_bank(bank, out)
        print(json.dumps({"status": "ok", "rows": info["rows"], "json": str(out / "source_ledger.json"),
                          "markdown": str(out / "source_ledger.md"),
                          "next": "Human pass: rewrite claims as general principles, fill the judgement columns, validate."},
                         ensure_ascii=False, indent=2))
        return 0

    ledger = Path(args.ledger).expanduser().resolve()
    if not ledger.is_file():
        print(json.dumps({"status": "error", "error": f"Not found: {ledger}"}))
        return 2
    result = validate(ledger)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
