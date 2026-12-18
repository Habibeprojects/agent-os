# Migrating SPA assets off a dev-domain CDN to self-hosted

If your build pipeline auto-generates `*.asset.json` files pointing at a third-party host (Lovable preview, Vercel deployment preview, Replit CDN, etc.) for images, fonts, or videos, follow this recipe to remove the dependency. The pattern is reusable for any source-controlled asset manifest format (Lovable, Builder.io, custom CMS exports, etc.).

## When to use

- `grep -roE 'https?://[^/]+/' dist/ --include='*.html' | sort -u` shows hostnames that aren't your canonical domain.
- The dev host in question is volatile (preview deployments get garbage-collected), has rate limits, or has an SLA you can't rely on.
- You're publishing an AI-crawlable site where GPTBot / ClaudeBot / OAI-SearchBot should never have to fetch third-party assets.

## Recipe (10 steps)

1. **Inventory first.** Enumerate every asset URL in `dist/` that points off-domain:
   ```bash
   grep -rohE 'https://<dev-host>/[a-zA-Z0-9/_.-]+' dist/ --include='*.html' --include='*.json' | sort -u
   ```
2. **Map URLs to local filenames.** For each unique URL, derive a clean filename (e.g. `og-agafay.jpg`). Avoid collisions: prefix a directory per source type (`public/og/`, `public/client-photos/`).
3. **Download in a batch.** Use `curl -fsSL` with a Python wrapper to cache + report failures:
   ```python
   import json, subprocess
   from pathlib import Path
   SRC = Path("src/assets")
   DST = Path("public/og"); DST.mkdir(parents=True, exist_ok=True)
   for m in sorted(SRC.glob("og-*.jpg.asset.json")):
       data = json.loads(m.read_text(encoding="utf-8"))
       out = DST / data["original_filename"]
       if out.exists(): continue
       subprocess.run(["curl", "-fsSL", "-o", str(out), data["url"]], check=True)
   ```
4. **Rewrite the manifest.** Replace each manifest's `url` field with the canonical-host URL:
   ```python
   data["url"] = f"https://www.<your-domain>/{dir_name}/{data['original_filename']}"
   ```
5. **Stage the static files in `public/`** so Vite copies them into `dist/` at build time. Vite treats anything under `public/` as a passthrough asset served from `/`.
6. **Rebuild and verify.** Run `npm run build`, then:
   ```bash
   grep -ro '<dev-host>' dist/ --include='*.html' --include='*.json'   # → must be 0
   grep -roE 'https://www\.<your-domain>/<dir>/' dist/ --include='*.html' | wc -l   # → must be ≥ previous off-host count
   ```
7. **Smoke-test live.** `curl -sL -o /tmp/x -w "%{http_code} %{size_download} %{content_type}\n" https://www.<your-domain>/<dir>/<file>` — must be 200 with the right MIME and real bytes. Watch out: `curl -I` (HEAD) returns `size_download=0` even on a working URL; use `curl -L -w "%{size_download}" -o /tmp/body` instead.
8. **Bundle size audit.** Self-hosted assets add bytes to your deployment. Check the new total: `du -sh public/<dir>`. If the dev CDN was serving 5 MB and your repo now holds 5 MB, that's the cost of self-hosting. Consider a dedicated image CDN if the count grows.
9. **Commit + push as one atomic change.** The manifest rewrite AND the downloaded files MUST land together — otherwise a partial deploy will produce broken images. Use a single commit with a clear message like `chore: migrate og/client images to self-hosted`.
10. **Add a regression test.** In your prod contract test, grep every rendered HTML for the old dev host: `text.includes("lovable.app")` → `failures.push(...)`. This prevents silent regressions when someone re-introduces a CDN reference.

## Pitfalls

- **`asset.json` files often have CRLF line endings on Windows.** A naive Python rewrite that uses `\n` only will fail to match when the file is later read by another tool. Either preserve CRLF or strip it consistently across the repo.
- **The asset bundle size on Vercel may spike.** A 5 MB image upload is fine; a 500 MB video directory will fail the upload. Verify with `du -sh public/<dir>` before commit.
- **If your host auto-creates HTTPS-only URLs**, make sure the `<link>` and `<img>` tags in the rendered HTML use `https://` — Vite's `<link>` with `protocol: 'https:'` is the safe form.
- **Don't skip the dev-host check after deployment.** `curl -sI https://www.<your-domain>/og/og-test.jpg` returning 200 on your production hostname is what proves the migration succeeded. A passing local `npm run build` does not.
