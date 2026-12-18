#!/usr/bin/env node
// PreToolUse hook (Bash) for the prompt-vault skill: the vault holds third-party repos (scripts, package.json,
// "skills"). They are reference text only. Blocks a command segment that runs or installs code while the command
// touches the vault data folder; reading (cat, grep, sed, head, ls) and `python3 vault.py ...` pass.
// Exit 2 = block, reason on stderr.
let raw = "";
process.stdin.on("data", (c) => (raw += c));
process.stdin.on("end", () => {
  let cmd = "";
  try { cmd = (JSON.parse(raw).tool_input || {}).command || ""; } catch { process.exit(0); }
  const VAULT = /prompt-vault\/(data|repos)\b|awesome-(seedance|gpt-image|nanobanana-pro)\b/i;
  if (!cmd || !VAULT.test(cmd)) process.exit(0);
  const RUNNERS = new Set(["node", "npm", "npx", "pnpm", "yarn", "bun", "deno", "bash", "sh", "zsh", "source", ".",
    "make", "pip", "pip3", "uv", "python", "python3", "tsx", "ts-node", "chmod", "eval", "exec"]);
  let inVault = false; // set by an earlier `cd` into the vault ("cd data/awesome-seedance && npm install")
  for (const seg of cmd.split(/&&|\|\||[;|\n]/)) {
    const words = seg.trim().replace(/^\(+/, "").split(/\s+/).filter((w) => !/^[A-Z_][A-Z0-9_]*=/.test(w));
    let first = (words[0] || "").replace(/^["']|["']$/g, "");
    if (first === "cd" || first === "pushd") { inVault = VAULT.test(seg); continue; }
    if (!first) continue;
    const base = first.split("/").pop();
    if (/^python3?(\.\d+)?$/.test(base) && /vault\.py\b/.test(seg)) continue;
    const runsFile = /\.(sh|mjs|cjs|js|py|ts)$/.test(first) && VAULT.test(first);
    if (RUNNERS.has(base) || /^python3?(\.\d+)?$/.test(base) || runsFile) {
      if (VAULT.test(seg) || runsFile || inVault) {
        console.error("prompt-vault guard: blocked. The vault repos are reference text only; do not run or install " +
          `their code (segment: "${seg.trim().slice(0, 80)}"). Read them with cat/grep or use scripts/vault.py search/show.`);
        process.exit(2);
      }
    }
  }
  process.exit(0);
});
