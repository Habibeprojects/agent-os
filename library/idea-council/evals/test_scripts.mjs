// Smoke tests (no network): node evals/test_scripts.mjs
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
const dir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../scripts");
let fails = 0;
const ok = (n, c, x = "") => { console.log(`${c ? "PASS" : "FAIL"}  ${n}${x ? "  " + x : ""}`); if (!c) fails++; };
const run = (f, ...a) => spawnSync("node", [path.join(dir, f), ...a], { encoding: "utf8" });
for (const f of ["evidence.mjs", "collect.mjs", "report.mjs"]) ok(`syntax ${f}`, spawnSync("node", ["--check", path.join(dir, f)]).status === 0);

const rd = fs.mkdtempSync(path.join(os.tmpdir(), "ic-")), items = path.join(rd, "items.json"), tags = path.join(rd, "tags.json");
fs.writeFileSync(items, JSON.stringify([
  { source: "hn", url: "https://news.ycombinator.com/item?id=1", text: "We still track bookings in a spreadsheet, I would pay for something simple." },
  { source: "appstore", url: "https://apps.apple.com/app/id1", title: "Too expensive", text: "Paying $60/month and it still double-books.", meta: { rating: 1 } },
  { source: "hn", url: "not-a-url", text: "rejected" },
]));
let r = run("evidence.mjs", "add", rd, "test", items);
ok("add accepts valid items and rejects bad ones", /added 2, duplicates 0, rejected 1/.test(r.stdout), r.stdout.trim());
r = run("evidence.mjs", "add", rd, "test", items);
ok("add de-duplicates", /added 0, duplicates 2/.test(r.stdout));
ok("search finds by regex", /E-test-1/.test(run("evidence.mjs", "search", rd, "spreadsheet").stdout));
const ch = JSON.parse(run("evidence.mjs", "chunks", rd, "1").stdout);
ok("chunks splits untagged ids", ch.length === 2 && ch[0][0] === "E-test-1");
fs.writeFileSync(tags, JSON.stringify([{ id: "E-test-1", pain: "bookings in spreadsheets", signals: ["workaround", "spend"], intensity: 4 }, { id: "E-x-9", pain: "ghost" }]));
ok("tag skips unknown ids", /tagged 1, skipped 1/.test(run("evidence.mjs", "tag", rd, "miner1", tags).stdout));
ok("pains counts tags", /1\s+bookings in spreadsheets/.test(run("evidence.mjs", "pains", rd).stdout));
ok("chunks skip tagged items", JSON.parse(run("evidence.mjs", "chunks", rd, "5").stdout).flat().join() === "E-test-2");
ok("collect explains usage", run("collect.mjs").status === 1);
ok("collect refuses a non-URL for web", /full URL/.test(run("collect.mjs", "web", rd, "example.com").stderr));
fs.writeFileSync(path.join(rd, "council.json"), JSON.stringify({ stop_reason: "test", pains: [], board: [{ round: 1, summary: "s", ranking: [{ idea: "A", total: 30, keep: true, reason: "r" }], findings: [] }],
  memo: { recommended: { name: "Test Idea", one_liner: "x", top_quotes: [{ id: "E-test-1", quote: "We still track bookings", url: "https://news.ycombinator.com/item?id=1" }] }, runners_up: [], validation_plan: {}, mvp_brief: {}, what_would_change_our_mind: [] } }));
r = run("report.mjs", rd);
ok("report renders and links quotes", r.status === 0 && /item\?id=1/.test(fs.readFileSync(path.join(rd, "report.html"), "utf8")));
fs.rmSync(rd, { recursive: true, force: true });
console.log(fails ? `${fails} failed` : "all passed"); process.exit(fails ? 1 : 0);
