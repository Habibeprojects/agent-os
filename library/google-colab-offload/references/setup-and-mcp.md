# Setup, MCP Connectors, Plan Perks & Troubleshooting

## Contents
1. [Google AI Plan GPU Math](#1-google-ai-plan-gpu-math)
2. [CLI Installation & Authentication](#2-cli-installation--authentication)
3. [Optional MCP Connectors (Colab, Blender, Higgsfield)](#3-optional-mcp-connectors-colab-blender-higgsfield)
4. [Bonus Google AI Plan Perks](#4-bonus-google-ai-plan-perks)
5. [Quick Troubleshooting](#5-quick-troubleshooting)

---

## 1. Google AI Plan GPU Math
Standalone Google Colab Pay-As-You-Go sells at **$9.99 per 100 Compute Units** (~10¢/CU).

| Plan Tier | Monthly Price | Included CU / mo | Standalone Value | Est. Starter T4 Hours |
|---|---:|---:|---:|---:|
| Google AI Plus | $4.99 | 50 CU | ~$5.00 | ~40 hrs |
| Google AI Pro | $19.99 | 200 CU | ~$19.98 | ~160 hrs |
| Google AI Ultra 5x | $99.99 | 1,000 CU | ~$99.90 | ~800 hrs + 24h bg |
| Google AI Ultra 20x | $199.99 | 2,000 CU | ~$199.80 | ~1,610 hrs + 24h bg |

- **Zero surprise billing:** Exhausting monthly CU never charges the user's card; Google drops back to the free tier until the next billing cycle.
- **Use it or lose it:** Monthly CU reset each billing cycle; standalone PAYG CU expire after 90 days.

---

## 2. CLI Installation & Authentication

### Install (macOS / Linux / WSL, Python 3.12+)
```bash
uv tool install google-colab-cli
# or: pip install google-colab-cli
```
On Windows, run inside WSL or connect the remote Google Colab MCP URL directly.

### Authenticate (simplest path: browser OAuth2, default in v0.8+)
```bash
colab usage
```
Opens a one-time Google browser sign-in flow and stores the token in the OS keyring. Verify anytime with `colab whoami` or `colab sessions`.

### Headless Linux / fallback auth (`gcloud` ADC, all 4 scopes required)
```bash
gcloud auth application-default login \
  --scopes=openid,https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/userinfo.email,https://www.googleapis.com/auth/colaboratory
colab --auth=adc usage
```
Do not confuse `colab auth` (which injects GCP creds *inside* a VM for BigQuery/GCS) with CLI auth above.

---

## 3. Optional MCP Connectors (Colab, Blender, Higgsfield)

### Google Colab Remote MCP (optional alongside CLI)
- **URL:** `https://colaboratory.googleapis.com/mcp`
- Lets MCP-compatible apps request Colab GPUs directly without CLI scripts. For SSH tunnels, file sync, and scripted automation, `google-colab-cli` remains the primary tool.

### Local Blender MCP (optional — Colab renders install Blender 5.2 remotely)
1. Install Blender free from `https://www.blender.org/download/`.
2. Enable the BlenderMCP addon (`Edit -> Preferences -> Add-ons`), open the `N` sidebar, and click **Connect to Claude**.
3. MCP config entry:
   ```json
   {
     "mcpServers": {
       "blender": { "command": "uvx", "args": ["blender-mcp"] }
     }
   }
   ```

### Higgsfield MCP (optional paid SaaS — ask before using)
- Per Agent OS low-cost rules, prefer already-paid **Google Flow** first for styling Colab 3D renders.
- If the user explicitly wants Higgsfield MCP: connect from Higgsfield integrations (or Claude Settings -> Connectors -> Higgsfield) and iterate on `magi_2` (~12.5–37.5 credits) before spending 4K credits on `seedance_2_5` or `kling_4_0`.

---

## 4. Bonus Google AI Plan Perks
- **Monthly Google Developer Credits:** `$10/mo` (Pro), `$40/mo` (Ultra 5x), `$100/mo` (Ultra 20x) at `https://me.developers.google.com/benefits`.
- **Gemini API CLI:** `github.com/google-gemini/gemini-api-cli` (already covered by installed `gemini-api-cli` plugin skill).
- **NotebookLM MCP:** `https://notebook.googleapis.com/mcp` (connect saved notes/PDFs straight to chat).

---

## 5. Quick Troubleshooting
- **401 / 403 auth error:** Run `colab whoami` to inspect scopes/expiry; re-run `colab usage` to refresh OAuth2 (or use the 4-scope `gcloud` ADC command above).
- **400 / GPU busy midday (L4 / A100 unavailable):** Fall back to `--gpu T4` (15 GB) or retry later.
- **Session not found / 404 on `exec`:** Backend pruned the VM. Run `colab sessions` and create a fresh session with `colab new -s <name> --gpu T4`.
- **Wedged kernel or timeout:** Run `colab restart-kernel -s <name>` (keeps VM) or `colab stop -s <name>` then re-create.
- **Private Chat UI shows Offline:** Confirm the port-11435 SSH tunnel is alive and test `curl -s http://127.0.0.1:11435/api/tags`.
- **Forgot active sessions:** Run `colab sessions`, then `colab stop -s <name>` (or `colab stop --all` in v0.8.1) and verify `Active assignments: 0`.
