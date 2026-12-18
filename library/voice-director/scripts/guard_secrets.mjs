#!/usr/bin/env node
// PreToolUse hook (Bash and PowerShell): blocks commands that would print a voice API key or dump environment
// variables (a key pasted into a variable NAME was exposed this way on 2026-10-08). Exit 2 = block, reason on stderr.
// Allowed: using a key (assigning it, passing it to a script), checking only its length.
let raw = "";
process.stdin.on("data", (c) => (raw += c));
process.stdin.on("end", () => {
  let cmd = "";
  try { cmd = JSON.parse(raw).tool_input?.command || ""; } catch { process.exit(0); }
  const KEYS = "(GEMINI_API_KEY|GOOGLE_API_KEY|ELEVENLABS_API_KEY|XI_API_KEY)";
  const rules = [
    [new RegExp(`\\b(echo|printf|Write-Host|Write-Output|cat|type|printenv)\\b[^|;&\\n]*${KEYS}`, "i"), "prints a voice API key"],
    [new RegExp(`(^|[;&|\\n]\\s*)\\$env:${KEYS}\\s*($|[;&|\\n])`, "i"), "prints a voice API key ($env:NAME on its own outputs it)"],
    // a bare read prints the value; an assignment ($env:X = ...) or .Length check does not
    [new RegExp(`(?<!=\\s*)\\[Environment\\]::GetEnvironmentVariable\\(\\s*['"]${KEYS}['"][^)]*\\)\\s*($|[;|\\n])`, "i"), "prints a voice API key (use .Length or assign it to $env:NAME)"],
    [/GetEnvironmentVariables\s*\(/i, "lists every environment variable (a key pasted into a variable name would be printed)"],
    [/\b(Get-ChildItem|gci|dir|ls)\s+env:/i, "lists every environment variable"],
    [/(^|[;&|\n]\s*)(printenv|env|set)\s*($|[;&|\n])/i, "dumps every environment variable"],
    // script one-liners: console.log / print of a key, or of the whole environment
    [new RegExp(`(console\\.(log|error|info)|print|pprint|sys\\.stdout\\.write)\\s*\\([^)]*(process\\.env|os\\.environ|os\\.getenv|getenv)[^)]*${KEYS}`, "i"), "prints a voice API key from a script"],
    [/(console\.(log|error|info)|print|pprint)\s*\(\s*(process\.env|os\.environ|dict\(os\.environ\))\s*\)/i, "prints every environment variable from a script"],
    [/JSON\.stringify\(\s*process\.env\s*\)/i, "prints every environment variable from a script"],
  ];
  for (const [re, why] of rules) {
    if (re.test(cmd)) {
      console.error(`voice-director guard: blocked, this command ${why}. Check a key by length only, e.g. ` +
        `([Environment]::GetEnvironmentVariable('GEMINI_API_KEY','User')).Length, and look up one variable by its exact name.`);
      process.exit(2);
    }
  }
  process.exit(0);
});
