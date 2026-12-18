#!/usr/bin/env node
/**
 * Lists this session's background tasks and flags the ones that have gone quiet,
 * so a wait loop, monitor or dev server that will never finish gets stopped
 * instead of silently burning the session.
 *
 * Usage:
 *   node check-tasks.mjs [--idle 120] [--all] [--json] [--dir <tasks dir>]
 *
 * Exit code 0 = nothing stalled, 1 = at least one stalled task (stop it).
 */
import { readdirSync, readFileSync, statSync, existsSync } from "node:fs";
import { join } from "node:path";
import { tmpdir, homedir } from "node:os";
import { execSync } from "node:child_process";

const args = process.argv.slice(2);
const flag = (name, fallback) => {
  const index = args.indexOf(`--${name}`);
  return index === -1 ? fallback : args[index + 1];
};
const idleLimitSec = Number(flag("idle", 120));
const showAll = args.includes("--all");
const asJson = args.includes("--json");

/**
 * Claude Code stores task output under <root>/<project-slug>/<session-id>/tasks.
 * Windows: <tmp>/claude. macOS and Linux: /tmp/claude-<uid> (macOS resolves it to /private/tmp).
 * The slug replaces every character that is not a letter or digit with "-", so a space in
 * the folder name becomes "-" too; the older Windows-only rule is kept as a second try.
 */
function projectSlugs(cwd) {
  const current = cwd.replace(/[^a-zA-Z0-9]/g, "-");
  const legacy = cwd.replace(/:[\\/]/, "--").replace(/[\\/]/g, "-");
  return [...new Set([current, legacy])];
}

function taskRoots() {
  const roots = [join(tmpdir(), "claude")];
  if (process.platform !== "win32") {
    const uid = typeof process.getuid === "function" ? process.getuid() : "";
    roots.push(`/private/tmp/claude-${uid}`, `/tmp/claude-${uid}`, "/tmp/claude");
  }
  return roots;
}

function resolveTaskDirs() {
  const explicit = flag("dir");
  if (explicit) return [explicit];
  const seen = new Set();
  const dirs = [];
  for (const root of taskRoots()) {
    for (const slug of projectSlugs(process.cwd())) {
      const projectDir = join(root, slug);
      if (!existsSync(projectDir)) continue;
      for (const session of readdirSync(projectDir)) {
        const dir = join(projectDir, session, "tasks");
        if (!existsSync(dir)) continue;
        const key = `${slug}/${session}`;
        if (seen.has(key)) continue;
        seen.add(key);
        dirs.push(dir);
      }
    }
  }
  return dirs.sort((a, b) => statSync(b).mtimeMs - statSync(a).mtimeMs);
}

// A task whose last line matches one of these has reported a terminal state; it is
// finishing or finished, not stuck, even if the file has been quiet for a while.
const DONE_PATTERNS = [/\[exited with code \d+\]/i, /^exit \d+$/im, /\bdone in \b/i, /\[killed\]/i];
// These say "still waiting" in the outputs this project produces, which is exactly
// the shape that has burned time before (CI polls, deploy waits, readiness loops).
const WAITING_PATTERNS = [/\bpending\b/i, /waiting for/i, /● Building/i, /still running/i, /Fetching deployment/i];

// Subagents (ids like a1b2c3d4e5f6a7b8c) get an .output file that stays empty for their
// whole life; their real activity is the transcript under ~/.claude/projects. Judging them
// by the empty .output file flags every live or finished agent as stalled.
const AGENT_ID = /^a[0-9a-f]{16}$/;
// An agent's model turn can run for minutes without writing, so only call it stalled
// after a much longer silence than a shell task.
const agentIdleLimitSec = Math.max(idleLimitSec, 900);

function agentTranscript(file, id) {
  const parts = file.split(/[\\/]/);
  // <tmp>/claude/<project-slug>/<session-id>/tasks/<id>.output
  const session = parts[parts.length - 3];
  const slug = parts[parts.length - 4];
  const path = join(homedir(), ".claude", "projects", slug, session, "subagents", `agent-${id}.jsonl`);
  return existsSync(path) ? path : null;
}

function agentFinished(lastLine) {
  if (/"toolEndsTurn":true/.test(lastLine) || /Report delivered to your caller/.test(lastLine)) return true;
  try {
    const entry = JSON.parse(lastLine);
    return entry.type === "assistant" && entry.message?.stop_reason === "end_turn";
  } catch {
    return false;
  }
}

function classifyAgent(file, id, transcript, now) {
  const stat = statSync(transcript);
  const idleSec = Math.round((now - stat.mtimeMs) / 1000);
  const ageSec = Math.round((now - statSync(file).birthtimeMs) / 1000);
  let lastLine = "";
  try {
    const lines = readFileSync(transcript, "utf8").split(/\r?\n/).filter((line) => line.trim());
    lastLine = lines[lines.length - 1] ?? "";
  } catch {
    lastLine = "";
  }
  let verdict = "active";
  if (agentFinished(lastLine)) verdict = "finished";
  else if (idleSec > agentIdleLimitSec) verdict = "stalled";
  else if (idleSec > idleLimitSec) verdict = "idle";
  return { id, kind: "agent", verdict, idleSec, ageSec, bytes: stat.size, tail: verdict === "finished" ? "<agent finished>" : "<subagent transcript>", file: transcript };
}

function classify(file, now) {
  const id = file.split(/[\\/]/).pop().replace(/\.output$/, "");
  if (AGENT_ID.test(id)) {
    const transcript = agentTranscript(file, id);
    if (transcript) return classifyAgent(file, id, transcript, now);
    // No transcript found: an empty file says nothing about an agent, so never flag it.
    const stat = statSync(file);
    if (stat.size === 0) {
      return { id, kind: "agent", verdict: "unknown", idleSec: Math.round((now - stat.mtimeMs) / 1000), ageSec: Math.round((now - stat.birthtimeMs) / 1000), bytes: 0, tail: "<subagent, transcript not found: check its notification>", file };
    }
  }
  const stat = statSync(file);
  const idleSec = Math.round((now - stat.mtimeMs) / 1000);
  const ageSec = Math.round((now - stat.birthtimeMs) / 1000);
  let tail = "";
  try {
    const text = readFileSync(file, "utf8");
    const lines = text.split(/\r?\n/).filter((line) => line.trim());
    tail = lines[lines.length - 1] ?? "";
  } catch {
    tail = "<unreadable>";
  }
  const done = DONE_PATTERNS.some((pattern) => pattern.test(tail));
  const waiting = WAITING_PATTERNS.some((pattern) => pattern.test(tail));
  const empty = stat.size === 0;

  let verdict = "active";
  if (done) verdict = "finished";
  else if (empty && idleSec > idleLimitSec) verdict = "stalled";
  else if (idleSec > idleLimitSec) verdict = waiting ? "stalled" : "idle";
  else if (waiting && idleSec > idleLimitSec / 2) verdict = "waiting";

  return {
    id,
    kind: "shell",
    verdict,
    idleSec,
    ageSec,
    bytes: stat.size,
    tail: tail.slice(0, 120),
    file,
  };
}

/**
 * Output going quiet does not mean the task ended: a server or a poll loop that printed
 * something once and kept running looks identical to a finished one. Anything still
 * listening on a local port is live work that has to be stopped deliberately.
 */
// Ports this project's local test environments use; anything here outlives its task.
const watchedPort = (port) => port === 3000 || port === 4319 || port === 5173 || (port >= 55000 && port <= 56000);

function listeningPortsWindows() {
  const out = execSync("netstat -ano", { encoding: "utf8", windowsHide: true, stdio: ["ignore", "pipe", "ignore"] });
  return out
    .split(/\r?\n/)
    .filter((line) => /LISTENING/i.test(line))
    .map((line) => line.trim().split(/\s+/))
    .filter((parts) => parts.length >= 5 && /^(127\.0\.0\.1|0\.0\.0\.0|\[::\]):(\d+)$/.test(parts[1]))
    .map((parts) => ({ port: Number(parts[1].split(":").pop()), pid: Number(parts[parts.length - 1]) }));
}

// macOS and Linux: lsof prints "COMMAND PID USER FD TYPE DEVICE SIZE/OFF NODE NAME (LISTEN)".
// It exits 1 when nothing is listening, and inside the Claude Code sandbox it only sees
// processes this command started, so an empty list there is not proof a port is free.
function listeningPortsUnix() {
  let out = "";
  try {
    out = execSync("lsof -nP -iTCP -sTCP:LISTEN", { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] });
  } catch (error) {
    out = typeof error.stdout === "string" ? error.stdout : "";
  }
  const found = new Map();
  for (const line of out.split(/\r?\n/).slice(1)) {
    const parts = line.trim().split(/\s+/);
    const name = parts.find((part) => /^(127\.0\.0\.1|\*|\[::1?\]|localhost):\d+$/.test(part));
    if (!name || parts.length < 9) continue;
    const port = Number(name.split(":").pop());
    found.set(`${port}/${parts[1]}`, { port, pid: Number(parts[1]) });
  }
  return [...found.values()];
}

function listeningPorts() {
  try {
    const all = process.platform === "win32" ? listeningPortsWindows() : listeningPortsUnix();
    return all.filter(({ port }) => watchedPort(port));
  } catch {
    return [];
  }
}

const dirs = resolveTaskDirs();
const now = Date.now();
const tasks = dirs
  .flatMap((dir) => readdirSync(dir).filter((name) => name.endsWith(".output")).map((name) => join(dir, name)))
  .map((file) => classify(file, now))
  .sort((a, b) => b.idleSec - a.idleSec);

const servers = listeningPorts();
const flagged = tasks.filter((task) => task.verdict === "stalled");
const shown = showAll ? tasks : tasks.filter((task) => task.verdict !== "finished");

if (asJson) {
  console.log(JSON.stringify({ stalled: flagged.map((task) => task.id), servers, tasks: shown }, null, 2));
} else if (!tasks.length) {
  console.log("No background task output in this session.");
} else {
  console.log(`${"TASK".padEnd(19)}${"KIND".padEnd(7)}${"VERDICT".padEnd(10)}${"IDLE".padEnd(9)}${"AGE".padEnd(9)}LAST LINE`);
  for (const task of shown) {
    const idle = `${task.idleSec}s`.padEnd(9);
    const age = `${task.ageSec}s`.padEnd(9);
    console.log(`${task.id.padEnd(19)}${task.kind.padEnd(7)}${task.verdict.padEnd(10)}${idle}${age}${task.tail || (task.bytes ? "" : "<no output>")}`);
  }
  if (!shown.length) console.log(`(all ${tasks.length} task(s) finished; --all lists them)`);
  if (servers.length) {
    console.log("\nStill listening (a task started these and they outlive it):");
    for (const { port, pid } of servers) console.log(`  port ${port} pid ${pid} — stop it when the work that needed it is done`);
  }
  if (flagged.length) {
    console.log(`\n${flagged.length} stalled: ${flagged.map((task) => task.id).join(", ")}`);
    console.log("Stop each one with TaskStop, then decide the next action yourself — do not keep waiting.");
  } else if (!servers.length) {
    console.log("\nNothing stalled, nothing left listening.");
  }
}

process.exit(flagged.length || servers.length ? 1 : 0);
