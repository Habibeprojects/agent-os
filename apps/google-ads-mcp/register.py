#!/usr/bin/env python3
"""Add this server to Claude Code's user settings (~/.claude.json) as "google-ads". Usage: python3 register.py
Keeps a backup beside the file and prints server names only."""
import json
import pathlib
import shutil
import sys

path = pathlib.Path.home() / ".claude.json"
server = str(pathlib.Path(__file__).resolve().parent / "server.py")
data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
servers = data.setdefault("mcpServers", {})
want = {"type": "stdio", "command": sys.executable, "args": [server]}
if servers.get("google-ads") == want:
    print("google-ads is already registered")
else:
    if path.exists():
        shutil.copy2(path, path.with_name(".claude.json.bak-google-ads-mcp"))
    servers["google-ads"] = want
    tmp = path.with_name(".claude.json.tmp-google-ads-mcp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)
    print("registered google-ads. It loads in the next Claude Code session.")
print("user MCP servers now: " + ", ".join(sorted(servers)))
