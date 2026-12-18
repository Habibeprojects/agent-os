# SPA prerender build guard and deployment verification

## Contents
- Durable root-cause pattern
- RED/GREEN reproduction
- Windows preview-process lifecycle
- Canonical content source for sitemap routes
- Sitemap and output-boundary safety
- Browser availability on CI and Vercel
- Canonical-host migration
- Verification evidence to report

Use this recipe when a Vite/React SPA has a prerender script but production money pages still return 404, ship an empty shell, or disappear after a normal build.

## Durable root-cause pattern

A separate `build:seo` command is not enough when the host runs `npm run build` by default. `vite build` empties `dist/`, so a previously prerendered tree can look healthy locally and then vanish on the next deployment.

Make the default production command the complete pipeline:

```json
{
  "scripts": {
    "build": "vite build && node scripts/prerender.mjs && node scripts/verify-seo-build.mjs",
    "build:spa": "vite build",
    "build:seo": "npm run build",
    "verify:seo": "node scripts/verify-seo-build.mjs"
  }
}
```

Keep `build:spa` only for explicit local troubleshooting. The normal host path must always include prerendering and artifact verification.

## RED/GREEN reproduction

Before changing the build command:

1. Run plain `npm run build`.
2. Assert that representative files exist, for example:
   - `dist/tours/<money-slug>/index.html`
   - `dist/blog/index.html`
   - translated equivalents
   - `dist/404.html`
3. Confirm the assertion fails.
4. Change the default build pipeline.
5. Re-run and require the artifact verifier to pass.

A useful verifier should fail the build when:

- Any sitemap `<loc>` lacks a matching `dist/<path>/index.html`.
- **Any generated route** (not only a representative sample) lacks an H1, meaningful body size, or rendered content.
- A route does not have exactly one canonical whose exact normalized URL matches its sitemap URL, including `/fr` and `/es` prefixes.
- Any sitemap `<loc>` or alternate `href` has the wrong exact origin, credentials, query, fragment, encoded traversal/backslash, or malformed URL.
- Any generated hreflang points away from the canonical origin.
- `404.html` is absent.
- Sitemap/canonical/robots/llms use a hostname that redirects to another hostname.
- Crawlable homepage links are missing from the sitemap.

Do not infer deployment health from a successful client-side click or a stale `dist/` tree. A five-route sample can miss dozens of broken localized canonicals; artifact verification should iterate the complete sitemap.

## Windows preview-process lifecycle

Avoid starting Vite with `npx.cmd` plus `shell: true`. Killing the returned child can terminate only the shell wrapper while the Vite process keeps pipes open, causing an otherwise successful build to hang.

Start Vite as a direct Node child, bind it to loopback, and require `strictPort`:

```js
const viteCli = join(root, "node_modules", "vite", "bin", "vite.js");
const child = spawn(
  process.execPath,
  [viteCli, "preview", "--host", "127.0.0.1", "--port", String(port), "--strictPort"],
  { cwd: root, stdio: ["ignore", "pipe", "pipe"], windowsHide: true },
);
```

**Never “free” a fixed build port by enumerating listeners and force-killing their PIDs.** A build must not terminate an unrelated user or system process. Probe the port first with `node:net`; if occupied, fail with a clear error. Then race HTTP readiness against the direct child’s `exit` event so the crawler cannot silently attach to a stale or unrelated listener.

Shutdown contract:

1. Send `SIGTERM` to the direct Vite child.
2. Await the child `close` event with a short timeout (all stdio handles are closed).
3. Fall back to `SIGKILL` only if it does not close.
4. Add lifecycle tests that:
   - start, fetch, and stop the preview server;
   - prove an occupied port is rejected without killing its owner;
   - prove child exit before readiness rejects immediately.

## Canonical content source for sitemap routes

Never derive route taxonomy from a translation/content export unless that export retains routing fields. Translation JSON often omits fields such as `kind`, causing every package to be classified as a tour.

Prefer the canonical product model and extract at least `(slug, kind)`. Fail generation if no pairs are found. Then map routes from the actual kind:

```text
kind=tour     -> /tours/<slug>
kind=package  -> /packages/<slug>
```

Also test rendered internal links against sitemap paths. This catches:

- Footer links using the wrong route family.
- Package cards absent from the sitemap.
- Sitemap `/tours/slug` while the UI links `/packages/slug`.
- Newly published blog posts not entering the prerender route list.

## Sitemap and output-boundary safety

Treat sitemap content as untrusted build input even when it is generated locally:

1. Parse every `<loc>` and alternate `href` with `URL`.
2. Require the exact HTTPS canonical origin—not a string-prefix check.
3. Reject credentials, query strings, fragments, backslashes, encoded traversal/backslash patterns, and malformed paths.
4. Resolve each route output directory and assert `path.relative(dist, target)` does not escape `dist` before writing `index.html`.
5. Validate extracted slugs against a conservative route regex such as `[a-z0-9]+(?:-[a-z0-9]+)*`; fail generation on unsafe input.
6. XML-escape every emitted URL attribute/value.
7. Make non-2xx navigation and React readiness timeouts fatal. Never catch-and-ignore readiness and then count an empty shell as a successful snapshot.

Cover these boundaries with deterministic malicious fixtures: foreign origins, credentials, query/fragment URLs, `%2e%2e`, `%5c`, alternate-link contamination, and `../../` output attempts.

## Browser availability on CI and Vercel

A browser-based prerender can pass locally only because Chrome/Edge is installed on the developer machine, then fail on a Linux hosting builder with:

```text
Error: No Chrome/Edge found. Set PUPPETEER_EXECUTABLE_PATH.
```

`puppeteer-core` deliberately ships without a browser. For build-time prerendering, use maintained `puppeteer` so its install lifecycle downloads a compatible managed browser. Resolve executables in this order:

1. Explicit `PUPPETEER_EXECUTABLE_PATH` or `CHROME_PATH` when it points to a real file.
2. Puppeteer’s managed executable.
3. Known system Chrome/Edge paths as a final fallback.
4. Otherwise fail with one actionable error—never silently skip prerendering.

Keep the resolver async because current Puppeteer versions may return a promise from `executablePath()`:

```js
import { existsSync } from "node:fs";
import puppeteer from "puppeteer";

export async function findChrome({ env = process.env, systemCandidates = [] } = {}) {
  for (const candidate of [env.PUPPETEER_EXECUTABLE_PATH, env.CHROME_PATH].filter(Boolean)) {
    if (existsSync(candidate)) return candidate;
  }

  try {
    const managed = await puppeteer.executablePath();
    if (managed && existsSync(managed)) return managed;
  } catch {
    // Continue to system fallbacks.
  }

  for (const candidate of systemCandidates) {
    if (existsSync(candidate)) return candidate;
  }
  throw new Error("No browser executable found; install Puppeteer's managed browser or set PUPPETEER_EXECUTABLE_PATH.");
}
```

Regression coverage must force `systemCandidates: []` and assert that the returned managed path exists. To prove a warm local cache is not hiding the defect, use a temporary empty `PUPPETEER_CACHE_DIR`, run `npm rebuild puppeteer`, then run the resolver test with that same cache directory. Delete only the temporary cache afterward. Run these as separate terminal calls for users who require one-command-at-a-time execution.

A full production build should log the selected managed browser path and still prerender every sitemap route. Do not treat a successful browser resolver unit test alone as sufficient.

Operational notes:

- Vercel normally installs dev dependencies during the build, so build-only Puppeteer can remain in `devDependencies`; confirm the project has not configured production-only installs or `PUPPETEER_SKIP_DOWNLOAD`.
- Pin the version through the lockfile and avoid unsupported Puppeteer releases.
- `@sparticuz/chromium` is primarily useful when Chromium must execute inside a serverless runtime. A build-time prerender generally needs standard Puppeteer instead.
- Browser-download size and install time are deployment costs; preserve the hosting build cache, but also keep the clean-cache regression probe.

## Canonical-host migration

If the apex redirects to `www` (or vice versa), use the final 200 hostname consistently in:

- Canonical links
- Hreflang
- Sitemap `<loc>` and alternates
- JSON-LD IDs and URLs
- Open Graph URLs
- `robots.txt` sitemap declaration
- `llms.txt`

Add a build assertion that representative generated HTML and public crawler files contain no reference to the redirecting origin.

## Verification evidence to report

Report exact observed output, not a prediction:

- Number of sitemap routes.
- Number successfully prerendered and failed.
- Whether `404.html` exists.
- Artifact-verifier result.
- Type-check result.
- Preview lifecycle-test result.
- Whether changes are only local or actually deployed and live-tested.

A green local build is not proof of production deployment. A successful Git push is also not proof that the hosting integration fired.

After pushing:

1. Verify the remote branch SHA equals the local commit.
2. Poll a route whose expected response changed, checking HTTP status **and initial HTML** (H1 + exact canonical), not only the homepage.
3. Probe a blog route, policy/about route, `/fr` and `/es` routes, and a fabricated URL that must remain 404.
4. Inspect hosting headers such as `Last-Modified`, cache age and deployment IDs. An old timestamp plus old 404 behavior means the deployment did not trigger even if GitHub is current.
5. If Git integration did not fire, use an authenticated host CLI or reconnect the project integration; do not report “deployed” until live probes pass.
6. Use unbuffered output or short single probes for deployment polling so a timed-out command does not hide every intermediate attempt.