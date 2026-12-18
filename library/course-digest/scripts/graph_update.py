"""Incremental graphify update for the notes this skill wrote to the vault.

Run with the interpreter that has graphify installed (the vault keeps its path in
<vault>/graphify-out/.graphify_python) and with the vault as the working directory:

    cd <vault>
    <graphify python> graph_update.py detect  --project P
    <graphify python> graph_update.py prep    --project P      # skeleton + chunk lists for the subagents
    ... dispatch one subagent per chunk (references/05-vault-and-graph.md) ...
    <graphify python> graph_update.py merge   --project P
    <graphify python> graph_update.py cluster --project P      # or `place` for a small update: existing communities stay as they are
    py -m graphify export html
    <graphify python> graph_update.py finish  --project P

Why a skeleton: document nodes, wikilink edges and shared course/topic/tool nodes are facts a script can
write exactly, so the LLM agents only extract the concept layer. Only this project's notes are extracted;
other changed vault files stay unstamped and are picked up by a later update.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import NEED_FULL, load_config, load_notes, parser, project_dir, read_json, slug, utf8  # noqa: E402

WIKI = re.compile(r"\[\[([^\]|#]+)(?:[|#][^\]]*)?\]\]")
SPEC = Path.home() / ".claude" / "skills" / "graphify" / "references" / "extraction-spec.md"


def stem_id(relpath: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", re.sub(r"\.md$", "", relpath).lower()).strip("_")


class Env:
    def __init__(self, project: Path):
        self.project = project
        self.cfg = load_config(project, NEED_FULL)
        self.v = self.cfg["vault"]
        self.vault = Path(self.v["root"])
        self.out = self.vault / "graphify-out"
        self.folder = self.v["folder"].replace("\\", "/") + "/"
        self.gp = self.v.get("graphPrefix", slug(self.cfg["slug"]))

    def rel(self, p: str) -> str:
        return str(Path(p).relative_to(self.vault)).replace("\\", "/")

    def mine_rels(self) -> set[str]:
        extra = {f"{self.v.get('projects', '10 Projects')}/{self.v['planNote']}.md"} if self.v.get("planNote") else set()
        extra |= set(self.v.get("backlinks", []))
        return extra

    def is_mine(self, rel: str) -> bool:
        return rel.startswith(self.folder) or rel in self.mine_rels()


def cmd_detect(env: Env) -> None:
    from graphify.detect import detect_incremental
    result = detect_incremental(env.vault)
    (env.out / ".graphify_incremental.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    docs = result.get("new_files", {}).get("document", [])
    mine = [f for f in docs if env.is_mine(env.rel(f))]
    print(f"changed documents: {len(docs)}; belonging to this project: {len(mine)}; deleted: {len(result.get('deleted_files', []))}")
    print("other changed documents stay queued for a later update (they are not touched by this run).")


def cmd_prep(env: Env, chunk_size: int) -> None:
    inc = read_json(env.out / ".graphify_incremental.json")
    docs = inc["new_files"].get("document", [])
    mine = sorted((f for f in docs if env.is_mine(env.rel(f))), key=env.rel)
    print("project documents to extract:", len(mine), "of", len(docs), "changed")
    if not mine:
        sys.exit("nothing to do: run detect first, or the notes are unchanged")
    (env.out / ".graphify_detect.json").write_text(json.dumps({
        "files": {"document": mine}, "all_files": inc["files"], "total_files": len(mine),
        "total_words": inc.get("total_words", 0), "skipped_sensitive": inc.get("skipped_sensitive", []), "needs_graph": True},
        ensure_ascii=False), encoding="utf-8")
    shutil.copyfile(env.out / "graph.json", env.out / ".graphify_old.json")

    old = read_json(env.out / "graph.json")
    existing_doc = {str(n.get("source_file", "")).replace("\\", "/"): n["id"] for n in old["nodes"]
                    if n.get("file_type") == "document"}
    vault_notes: dict[str, list[str]] = defaultdict(list)
    for p in env.vault.rglob("*.md"):
        if "graphify-out" in p.parts or ".obsidian" in p.parts:
            continue
        vault_notes[p.stem].append(env.rel(str(p)))
    mine_by_rel = {env.rel(f): f for f in mine}
    nodes: list[dict] = []
    edges: list[dict] = []
    ids: set[str] = set()

    def add_node(nid, label, ftype, src):
        if nid not in ids:
            ids.add(nid)
            nodes.append({"id": nid, "label": label, "file_type": ftype, "source_file": src, "source_location": None,
                          "source_url": None, "captured_at": None, "author": None, "contributor": None})

    def add_edge(a, b, relation, src):
        edges.append({"source": a, "target": b, "relation": relation, "confidence": "EXTRACTED", "confidence_score": 1.0,
                      "source_file": src, "source_location": None, "weight": 1.0})

    def title_of(path: str) -> str:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if line.startswith("# "):
                return line[2:].strip()
        return Path(path).stem

    hub_rel = f"{env.folder}{env.v.get('hubName', env.cfg['title'] + ' Course - Hub')}.md"
    hub_abs = mine_by_rel.get(hub_rel) or mine[0]
    hub_id = stem_id(hub_rel) + "_document"
    skipped, made = Counter(), 0
    for f in mine:
        r = env.rel(f)
        sid = stem_id(r) + "_document"
        add_node(sid, title_of(f), "document", f)
        for name in {m.strip() for m in WIKI.findall(Path(f).read_text(encoding="utf-8"))}:
            cands = vault_notes.get(name, [])
            if len(cands) != 1:
                skipped["missing" if not cands else "ambiguous"] += 1
                continue
            tr = cands[0]
            tid = stem_id(tr) + "_document" if tr in mine_by_rel else existing_doc.get(tr)
            if not tid:
                skipped["target-not-in-graph"] += 1
                continue
            if tid != sid:
                add_edge(sid, tid, "references", f)
                made += 1
    print(f"wikilink edges: {made}; skipped: {dict(skipped)}")

    index = {r["n"]: r for r in read_json(env.project / "lesson_index.json")}
    notes = load_notes(env.project)
    prefix = env.v.get("lessonPrefix", "L")
    lesson_doc: dict[int, tuple[str, str]] = {}
    for r_, f in mine_by_rel.items():
        m = re.search(r"/Lessons/" + re.escape(prefix) + r" L(\d{3}) - ", r_)
        if m:
            lesson_doc[int(m.group(1))] = (stem_id(r_) + "_document", f)
    labels = env.cfg["stages"]
    title = env.cfg["title"]
    tool_seen: dict[str, set[int]] = defaultdict(set)
    tool_label: dict[str, str] = {}
    for n, l in notes.items():
        for t in l["tools"]:
            k = slug(t["name"])
            if k:
                tool_seen[k].add(n)
                tool_label.setdefault(k, t["name"].strip())
    for n, l in notes.items():
        if n not in lesson_doc:
            continue
        lid, lf = lesson_doc[n]
        cid = f"{env.gp}_course_{slug(index[n]['course'])}"
        add_node(cid, f"{title} course: {index[n]['course']}", "concept", hub_abs)
        add_edge(lid, cid, "references", lf)
        add_edge(hub_id, cid, "references", hub_abs)
        for s in l["stages"]:
            tid = f"{env.gp}_topic_{slug(s)}"
            add_node(tid, f"{labels.get(s, s)} ({title} course)", "concept", hub_abs)
            add_edge(lid, tid, "references", lf)
        for t in l["tools"]:
            k = slug(t["name"])
            if k and len(tool_seen[k]) >= 2:
                tid = f"{env.gp}_tool_{k}"
                add_node(tid, tool_label[k], "concept", hub_abs)
                add_edge(lid, tid, "references", lf)
    print(f"skeleton: {len(nodes)} nodes, {len(edges)} edges; shared tools: {sum(1 for s in tool_seen.values() if len(s) >= 2)}")
    (env.out / ".graphify_chunk_00.json").write_text(json.dumps(
        {"nodes": nodes, "edges": edges, "hyperedges": [], "input_tokens": 0, "output_tokens": 0}, ensure_ascii=False, indent=1), encoding="utf-8")
    lessons = [f for f in mine if "/Lessons/" in env.rel(f)]
    others = [f for f in mine if "/Lessons/" not in env.rel(f)]
    chunks = [lessons[i:i + chunk_size] for i in range(0, len(lessons), chunk_size)] + ([others] if others else [])
    payload = [{"chunk": i, "files": [{"path": f, "rel": env.rel(f), "doc_id": stem_id(env.rel(f)) + "_document", "stem": stem_id(env.rel(f))} for f in ch]}
               for i, ch in enumerate(chunks, start=1)]
    (env.out / ".graphify_chunks.json").write_text(json.dumps(payload, indent=1, ensure_ascii=False), encoding="utf-8")
    (env.out / ".graphify_uncached.txt").write_text("\n".join(mine), encoding="utf-8")
    print(f"chunks for subagents: {[len(c['files']) for c in payload]}  (chunk_ao_N.json is what each agent must write)")


def cmd_merge(env: Env) -> None:
    from graphify.build import build_merge
    from graphify.cache import save_semantic_cache
    chunks = sorted(env.out.glob(".graphify_chunk_ao_*.json"), key=lambda p: int(re.search(r"_(\d+)\.json", p.name).group(1)))
    parts = [env.out / ".graphify_chunk_00.json"] + chunks
    nodes, edges, hyper = [], [], []
    for p in parts:
        d = read_json(p)
        nodes += d.get("nodes", [])
        edges += d.get("edges", [])
        hyper += d.get("hyperedges", [])
        print(p.name, len(d.get("nodes", [])), "nodes", len(d.get("edges", [])), "edges")
    expected = len(read_json(env.out / ".graphify_chunks.json"))
    if len(chunks) < expected:
        sys.exit(f"only {len(chunks)} of {expected} agent chunks exist: wait for the missing agents before merging")
    seen, uniq = set(), []
    for n in nodes:
        if n["id"] in seen:
            continue
        seen.add(n["id"])
        if n.get("file_type") not in ("code", "document", "paper", "image", "rationale", "concept"):
            n["file_type"] = "concept"
        uniq.append(n)
    old_ids = {n["id"] for n in read_json(env.out / "graph.json")["nodes"]}
    known = seen | old_ids
    good, dropped = [], 0
    for e in edges:
        if e["source"] in known and e["target"] in known and e["source"] != e["target"]:
            e.setdefault("confidence_score", 1.0 if e.get("confidence") == "EXTRACTED" else 0.75)
            good.append(e)
        else:
            dropped += 1
    good_h = [h for h in hyper if len(h.get("nodes", [])) >= 3 and all(x in known for x in h["nodes"])]
    print(f"nodes {len(uniq)}, edges kept {len(good)}, dropped {dropped}, hyperedges {len(good_h)}/{len(hyper)}")
    new = {"nodes": uniq, "edges": good, "hyperedges": good_h, "input_tokens": 0, "output_tokens": 0}
    (env.out / ".graphify_semantic_new.json").write_text(json.dumps(new, ensure_ascii=False, indent=1), encoding="utf-8")
    uncached = [l for l in (env.out / ".graphify_uncached.txt").read_text(encoding="utf-8").splitlines() if l]
    print("cached files:", save_semantic_cache(uniq, good, good_h, root=str(env.vault), allowed_source_files=uncached, prompt_file=str(SPEC)))
    G = build_merge([new], graph_path=str(env.out / "graph.json"), prune_sources=None, root=str(env.vault), directed=False)
    print("merged graph:", G.number_of_nodes(), "nodes,", G.number_of_edges(), "edges")
    merged = {"nodes": [{"id": n, **d} for n, d in G.nodes(data=True)],
              "edges": [{**{k: v for k, v in d.items() if k not in ("_src", "_tgt", "source", "target")},
                         "source": d.get("_src", u), "target": d.get("_tgt", v)} for u, v, d in G.edges(data=True)],
              "hyperedges": list(G.graph.get("hyperedges", [])),
              "replaced_sources": sorted(str(s) for s in (G.graph.get("_replaced_sources") or ())),
              "input_tokens": 0, "output_tokens": 0}
    (env.out / ".graphify_extract.json").write_text(json.dumps(merged, ensure_ascii=False), encoding="utf-8")


def cmd_place(env: Env) -> None:
    """Small updates: keep every existing community and name exactly as it is and only place the new nodes.

    A full re-cluster is not deterministic: on a one-note update it renamed 941 existing nodes' communities.
    New nodes join the community most of their existing neighbours live in; ties and isolated nodes fall back to the
    community most new-node neighbours belong to overall (in practice the community of the notes the new note links to).
    """
    from graphify.analyze import god_nodes, suggest_questions, surprising_connections
    from graphify.build import build_from_json
    from graphify.cluster import score_all
    from graphify.export import to_json
    from graphify.report import generate
    ext = read_json(env.out / ".graphify_extract.json")
    detection = read_json(env.out / ".graphify_detect.json")
    comm_of = {n["id"]: n["community"] for n in ext["nodes"] if n.get("community") is not None}
    name_of = {n["community"]: n["community_name"] for n in ext["nodes"] if n.get("community") is not None}
    new_ids = [n["id"] for n in ext["nodes"] if n.get("community") is None]
    if not new_ids:
        sys.exit("no new nodes without a community: run merge first, or use cluster for a full re-cluster")
    nbrs = defaultdict(list)
    for e in ext["edges"]:
        nbrs[e["source"]].append(e["target"])
        nbrs[e["target"]].append(e["source"])
    overall = Counter(comm_of[x] for nid in new_ids for x in nbrs[nid] if x in comm_of)
    if not overall:
        sys.exit("the new nodes have no edges to existing notes: link them with [[wikilinks]] or run cluster")
    home = overall.most_common(1)[0][0]
    placed = {}
    for nid in new_ids:
        top = Counter(comm_of[x] for x in nbrs[nid] if x in comm_of).most_common()
        placed[nid] = home if (not top or (len(top) > 1 and top[0][1] == top[1][1])) else top[0][0]
    members = defaultdict(list)
    for n in ext["nodes"]:
        members[comm_of.get(n["id"], placed.get(n["id"]))].append(n["id"])
    G = build_from_json(ext, root=str(env.vault), directed=False)
    if ext.get("replaced_sources"):
        G.graph["_replaced_sources"] = set(ext["replaced_sources"])
    communities = {c: [m for m in ms if m in G] for c, ms in members.items()}
    labels = {c: name_of[c] for c in communities}
    for nid, c in placed.items():
        print(f"  {G.nodes[nid].get('label', nid)[:60]:60s} -> {name_of[c]}")
    cohesion = score_all(G, communities)
    questions = suggest_questions(G, communities, labels)
    if not to_json(G, communities, str(env.out / "graph.json"), community_labels=labels):
        sys.exit("graph.json write refused (shrink guard). Do not force it: the update lost nodes.")
    (env.out / "GRAPH_REPORT.md").write_text(generate(G, communities, cohesion, labels, god_nodes(G), surprising_connections(G, communities),
                                                       detection, {"input": 0, "output": 0}, str(env.vault), suggested_questions=questions), encoding="utf-8")
    print(f"graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges, {len(communities)} communities (existing ones untouched)")


def cmd_cluster(env: Env) -> None:
    from graphify.analyze import god_nodes, suggest_questions, surprising_connections
    from graphify.build import build_from_json
    from graphify.cluster import cluster, score_all
    from graphify.export import to_json
    from graphify.report import generate
    extraction = read_json(env.out / ".graphify_extract.json")
    detection = read_json(env.out / ".graphify_detect.json")
    old = read_json(env.out / ".graphify_old.json")
    root = str(env.vault)
    G = build_from_json(extraction, root=root, directed=False)
    if extraction.get("replaced_sources"):
        G.graph["_replaced_sources"] = set(extraction["replaced_sources"])
    communities = cluster(G)
    cohesion = score_all(G, communities)
    gods = god_nodes(G)
    surprises = surprising_connections(G, communities)
    # carry existing community names by majority vote over nodes that were already in the graph
    old_name = {n["id"]: n.get("community_name") for n in old["nodes"] if n.get("community_name")}
    labels, need = {}, {}
    for cid, members in communities.items():
        votes = Counter(old_name[m] for m in members if m in old_name)
        known = sum(votes.values())
        need_votes = 1 if len(members) <= 2 else max(2, 0.4 * known)
        if votes and votes.most_common(1)[0][1] >= need_votes and known >= 0.3 * len(members):
            labels[cid] = votes.most_common(1)[0][0]
        else:
            need[cid] = members
    manual_path = env.out / ".graphify_labels_manual.json"
    manual = read_json(manual_path) if manual_path.exists() else {}
    prefix = re.escape(env.v.get("lessonPrefix", "L"))
    hub_label = env.v.get("hubName", env.cfg["title"] + " Course - Hub")

    def name_for(members) -> str | None:
        lbls = [G.nodes[m].get("label", "") for m in members]
        if any(l == hub_label for l in lbls):
            return f"{env.cfg['title']} Course Hub and Topics"
        docs = [l for l in lbls if re.match(prefix + r" L\d{3} - ", l)]
        if len(docs) == 1:
            mm = re.match(prefix + r" L(\d{3}) - (?:\d+ - )?(.*)", docs[0])
            return f"L{mm.group(1)}: {mm.group(2)}"[:64]
        for anchor, name in manual.items():
            if any(anchor in l for l in lbls):
                return name
        return None

    for cid, members in list(need.items()):
        nm = name_for(members)
        if nm:
            labels[cid] = nm
            del need[cid]
    for cid, members in list(need.items()):  # fallback so the run never stops on a naming gap
        lbls = [G.nodes[m].get("label", "") for m in members]
        docs = [l for l in lbls if re.match(prefix + r" L\d{3} - ", l)]
        labels[cid] = (docs[0] if docs else lbls[0])[:64]
        print(f"  fallback name for community {cid}: {labels[cid]}  (add an anchor to .graphify_labels_manual.json to rename)")
    seen = Counter(labels.values())
    for cid, name in list(labels.items()):
        if seen[name] > 1:
            labels[cid] = f"{name} ({cid})"
    questions = suggest_questions(G, communities, labels)
    wrote = to_json(G, communities, str(env.out / "graph.json"), community_labels=labels)
    if not wrote:
        sys.exit("graph.json write refused (shrink guard). Do not force it: the update lost nodes.")
    (env.out / "GRAPH_REPORT.md").write_text(generate(G, communities, cohesion, labels, gods, surprises, detection,
                                                       {"input": 0, "output": 0}, root, suggested_questions=questions), encoding="utf-8")
    print(f"graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges, {len(communities)} communities, all named")


def cmd_finish(env: Env) -> None:
    from graphify.cli import _stamped_manifest_files
    from graphify.detect import save_manifest
    inc = read_json(env.out / ".graphify_incremental.json")
    new = read_json(env.out / ".graphify_semantic_new.json")
    files = _stamped_manifest_files(inc["files"], new, env.vault)
    stamped = {f for fl in files.values() for f in fl}
    dispatched = set(read_json(env.out / ".graphify_detect.json")["files"]["document"])
    save_manifest(files, root=str(env.vault), scan_corpus={f for fl in inc["files"].values() for f in fl}, clear_semantic=(dispatched - stamped) or None)
    others = [f for f in inc["new_files"].get("document", []) if f not in dispatched]
    print(f"manifest saved: {len(stamped & dispatched)} of {len(dispatched)} project documents stamped; {len(others)} other changed documents left for a later update")


def main() -> None:
    utf8()
    ap = parser(__doc__)
    ap.add_argument("step", choices=["detect", "prep", "merge", "cluster", "place", "finish"])
    ap.add_argument("--chunk-size", type=int, default=19)
    args = ap.parse_args()
    env = Env(project_dir(args))
    if not (env.out / "graph.json").exists():
        sys.exit(f"{env.out / 'graph.json'} does not exist: build the vault graph once with /graphify before updating it")
    {"detect": cmd_detect, "prep": lambda e: cmd_prep(e, args.chunk_size), "merge": cmd_merge, "cluster": cmd_cluster, "place": cmd_place, "finish": cmd_finish}[args.step](env)


if __name__ == "__main__":
    main()
