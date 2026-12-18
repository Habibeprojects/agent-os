"""Create a course-digest project directory and render the agent briefs into it.

    python init_project.py --project DIR                 # first time: config template + folders
    python init_project.py --project DIR --briefs        # after course.config.json is filled in (and re-run after make_agent_inputs)
    python init_project.py --project DIR --briefs --python "C:/path/to/python.exe"

--briefs writes analysis_brief.md, synthesis_brief.md and graph_agent_spec.md into the project with the
title, topic, stage list, script paths and (when groups.json exists) the lesson-to-notes-file map filled in.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import NEED_FULL, load_config, parser, project_dir, read_json, utf8  # noqa: E402

SKILL = Path(__file__).resolve().parent.parent


def main() -> None:
    utf8()
    ap = parser(__doc__)
    ap.add_argument("--briefs", action="store_true")
    ap.add_argument("--python", default=sys.executable, help="interpreter to name in the briefs' validator commands")
    args = ap.parse_args()
    project = Path(args.project).resolve()
    if not args.briefs:
        project.mkdir(parents=True, exist_ok=True)
        for d in ("notes", "synthesis"):
            (project / d).mkdir(exist_ok=True)
        cfg = project / "course.config.json"
        if not cfg.exists():
            shutil.copyfile(SKILL / "assets" / "course.config.template.json", cfg)
            print(f"wrote {cfg}: fill in slug, title, topic, stages, themes, guide and vault, then run with --briefs")
        else:
            print(f"{cfg} already exists")
        return
    project = project_dir(args)
    cfg = load_config(project, NEED_FULL)
    stages = ", ".join(cfg["stages"])
    spine = next((t for t in cfg["themes"] if t.get("lessons")), None)
    spine_txt = (f"Lessons {', '.join(str(n) for n in spine['lessons'])} are the creator teaching their own system (the spine)."
                 if spine else "")
    group_map = ""
    if (project / "groups.json").exists():
        rows = []
        for g in read_json(project / "groups.json"):
            ns = [r["n"] for r in g["lessons"]]
            rows.append(f"  {g['id']} = lessons {ns[0]}-{ns[-1]} ({g['course']})")
        group_map = "\n".join(rows)
    subs = {"{{TITLE}}": cfg["title"], "{{TOPIC}}": cfg.get("topic", cfg["title"]), "{{STAGES}}": stages,
            "{{PROJECT}}": str(project).replace("\\", "/"), "{{SKILL}}": str(SKILL).replace("\\", "/"),
            "{{PY}}": f'"{args.python}"'.replace("\\", "/"), "{{GROUP_MAP}}": group_map or "  (run make_agent_inputs.py, then re-run --briefs)",
            "{{SPINE}}": spine_txt, "{{VAULT}}": str(cfg.get("vault", {}).get("root", "<vault>")).replace("\\", "/")}
    for src, dst in (("analysis-brief.md", "analysis_brief.md"), ("synthesis-brief.md", "synthesis_brief.md"), ("graph-agent-spec.md", "graph_agent_spec.md")):
        text = (SKILL / "references" / src).read_text(encoding="utf-8")
        for k, v in subs.items():
            text = text.replace(k, v)
        (project / dst).write_text(text, encoding="utf-8")
        print("wrote", project / dst)


if __name__ == "__main__":
    main()
