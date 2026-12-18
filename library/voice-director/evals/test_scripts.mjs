// Smoke tests (no network, no API calls): node evals/test_scripts.mjs
import { spawnSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";
const dir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../scripts");
let fails = 0;
const ok = (name, cond, extra = "") => { console.log(`${cond ? "PASS" : "FAIL"}  ${name}${extra ? "  " + extra : ""}`); if (!cond) fails++; };
const guard = (command) => spawnSync("node", [path.join(dir, "guard_secrets.mjs")], { input: JSON.stringify({ tool_input: { command } }), encoding: "utf8" }).status;

ok("guard blocks echo of a key", guard("echo $GEMINI_API_KEY") === 2);
ok("guard blocks Write-Host of a key", guard("Write-Host $env:ELEVENLABS_API_KEY") === 2);
ok("guard blocks bare $env:KEY", guard("$env:GEMINI_API_KEY") === 2);
ok("guard blocks a bare GetEnvironmentVariable read", guard("[Environment]::GetEnvironmentVariable('GEMINI_API_KEY','User')") === 2);
ok("guard blocks listing all variables", guard("[Environment]::GetEnvironmentVariables('User').Keys") === 2);
ok("guard blocks Get-ChildItem env:", guard("Get-ChildItem env: | Select Name") === 2);
ok("guard blocks printenv", guard("printenv") === 2);
ok("guard allows assigning the key for a child process", guard("$env:GEMINI_API_KEY = [Environment]::GetEnvironmentVariable('GEMINI_API_KEY','User'); node gvoice.mjs find") === 0);
ok("guard allows a length check", guard("([Environment]::GetEnvironmentVariable('GEMINI_API_KEY','User')).Length") === 0);
ok("guard allows ordinary commands", guard("ffmpeg -i a.wav b.wav") === 0);
ok("guard blocks node -e printing a key", guard(`node -e "console.log(process.env.GEMINI_API_KEY)"`) === 2);
ok("guard blocks python printing a key", guard(`python -c "import os; print(os.environ['GEMINI_API_KEY'])"`) === 2);
ok("guard blocks dumping process.env", guard(`node -e "console.log(process.env)"`) === 2);
ok("guard allows reading a key into a variable in a script", guard(`node -e "const k = process.env.GEMINI_API_KEY; console.log(k ? k.length : 0)"`) === 0);

const env = { ...process.env }; delete env.GEMINI_API_KEY; delete env.GOOGLE_API_KEY;
const g = spawnSync("node", [path.join(dir, "gvoice.mjs"), "find"], { env, encoding: "utf8" });
ok("gvoice explains a missing key", g.status === 1 && /GEMINI_API_KEY is not set/.test(g.stderr));
for (const f of ["gvoice.mjs", "guard_secrets.mjs"]) ok(`syntax ${f}`, spawnSync("node", ["--check", path.join(dir, f)]).status === 0);
for (const f of ["ear.py", "split_lines.py"]) {
  const r = spawnSync("python", ["-c", `import ast,sys; ast.parse(open(r'${path.join(dir, f)}', encoding='utf-8').read())`], { encoding: "utf8" });
  ok(`syntax ${f}`, r.status === 0, r.stderr.trim().split("\n").pop() || "");
}
const tt = spawnSync("python", [path.resolve(dir, "../evals/test_text.py")], { encoding: "utf8" });
ok("ear text normalisation tests", tt.status === 0, (tt.stdout.match(/FAIL.*/g) || []).join("; "));
const e = spawnSync("python", [path.join(dir, "ear.py"), "no_such_dir"], { encoding: "utf8" });
ok("ear.py names a missing path", e.status !== 0 && /not found/.test(e.stderr + e.stdout));
console.log(fails ? `${fails} failed` : "all passed");
process.exit(fails ? 1 : 0);
