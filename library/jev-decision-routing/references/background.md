# Jev background

History and provider detail moved out of SKILL.md. Nothing here changes how the skill is used.

## What Jev is

Jev is TypeSafe's System One decision model. It is a narrow decision tool, not a chat model, code writer, or replacement for Claude Code, Codex, Gemini or Antigravity.

## Provider

- Endpoint: `https://openrouter.ai/api/v1/systemone`, model `typesafe/jev-1.13`.
- The helper posts `{"model", "state", "questions"}` with a 45-second timeout and identifies itself as a Jev decision helper (with a placeholder referer).
- Key lookup order: `OPENROUTER_API_KEY`, `TYPESAFE_API_KEY`, then `OPENROUTER_API_KEY=` in a `.env` file in a config folder you choose.

## Helper copies

- `$HOME/.claude/tools/jev/jev_decide.py`: the copy the global CLAUDE.md calls; SKILL.md uses this one.
- You may keep identical copies for other agents, as long as SKILL.md points at one path.

## Agent and subagent installation

The same skill and helper are installed for each agent you use (Claude Code, Codex, Antigravity/Gemini). Restart each agent session so skill discovery refreshes. Subagents inherit the policy when the parent attaches this skill or asks for Jev routing. Jev does not change the model a chat session uses.

## Verification at install

After installing, make one real non-sensitive smoke call. Without purchased credits the helper reaches OpenRouter and gets HTTP 402, which is the expected fallback case. Never expose the credential value.
