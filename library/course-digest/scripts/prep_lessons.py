"""Turn _payload.json (copied out of the signed-in Skool pane) into lessons.json and locked.json.

    python prep_lessons.py --project DIR

_payload.json shape (written by pane/3_copy_payload.js):
    {"scrapedAt": ..., "community": ..., "lessons": [{"course","trail","id","title","meta":{desc,videoLink,videoLenMs,resources}}],
     "locked": [{"title","lock","lessons":[...]}]}
Adds a plain-text "body" to every lesson and prints what the written material actually contains, because
in most courses the "body" is only a YouTube description and the real content is in the video.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import load_config, parser, project_dir, read_json, render_skool_desc, utf8, write_json  # noqa: E402


def main() -> None:
    utf8()
    args = parser(__doc__).parse_args()
    project = project_dir(args)
    load_config(project)
    payload = read_json(project / "_payload.json")
    lessons = payload["lessons"]
    for lesson in lessons:
        lesson["body"] = render_skool_desc(lesson["meta"].get("desc", ""))
    write_json(project / "lessons.json", lessons)
    write_json(project / "locked.json", payload.get("locked", []))

    with_body = [l for l in lessons if l["body"]]
    print(f"lessons: {len(lessons)}   with written body: {len(with_body)}   locked courses: {len(payload.get('locked', []))}")
    by_course: dict[str, list] = {}
    for l in lessons:
        by_course.setdefault(l["course"], []).append(l)
    total = 0.0
    for course, items in by_course.items():
        minutes = sum(i["meta"].get("videoLenMs", 0) for i in items) / 60000
        total += minutes
        hosts = {("youtube" if "youtu" in (i["meta"].get("videoLink") or "") else "loom" if "loom.com" in (i["meta"].get("videoLink") or "")
                  else "vimeo" if "vimeo" in (i["meta"].get("videoLink") or "") else "other/none") for i in items}
        print(f"  {course}: {len(items)} lessons, {minutes / 60:.1f} h video, hosts: {', '.join(sorted(hosts))}")
    print(f"total video: {total / 60:.1f} h")
    for c in payload.get("locked", []):
        why = "needs a paid tier" if c.get("lock") == 1 else "access-restricted"
        print(f"  NOT FETCHED (locked, {why}): {c['title']} - {len(c['lessons'])} lesson(s)")
    thin = sum(1 for l in with_body if len(l["body"]) < 200)
    print(f"written bodies under 200 chars (usually a promo link): {thin} of {len(with_body)}")


if __name__ == "__main__":
    main()
