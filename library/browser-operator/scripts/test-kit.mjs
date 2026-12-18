#!/usr/bin/env node
// Self-test for kit.js in real headless Chrome/Edge over the DevTools protocol. No npm packages; Node 22+
// (built-in WebSocket). Usage: node scripts/test-kit.mjs   -> one PASS/FAIL line per check, exit 1 on failure.
import { spawn } from "node:child_process";
import { existsSync, readFileSync, mkdtempSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const kit = readFileSync(join(here, "kit.js"), "utf8");
const browsers = [
  "C:/Program Files/Google/Chrome/Application/chrome.exe",
  "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
  "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
  "C:/Program Files/Microsoft/Edge/Application/msedge.exe",
  "/usr/bin/google-chrome", "/usr/bin/chromium", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
];
const exe = browsers.find(existsSync);
if (!exe) { console.error(`No Chrome or Edge found. Looked in:\n  ${browsers.join("\n  ")}`); process.exit(1); }

const dir = mkdtempSync(join(tmpdir(), "kit-test-"));
const page = join(dir, "page.html");
writeFileSync(page, `<!doctype html><meta charset="utf-8"><title>kit test</title>
<input id="name"><span id="seen"></span>
<script>
  // Mimic a controlled input: the framework only learns values through 'input' events.
  const n = document.getElementById('name');
  n.addEventListener('input', e => document.getElementById('seen').textContent = e.target.value);
</script>
<div id="host"></div>
<script>
  const root = document.getElementById('host').attachShadow({mode:'open'});
  root.innerHTML = '<button id="deepbtn">Save draft</button>';
  root.getElementById('deepbtn').addEventListener('click', () => document.body.dataset.saved = 'yes');
</script>
<div id="ed" contenteditable="true"><p>old</p></div>
<script>
  // Mimic an editor's paste handler: parse text/html from the clipboard event and take over.
  document.getElementById('ed').addEventListener('paste', e => {
    const html = e.clipboardData.getData('text/html'); if (!html) return;
    e.preventDefault(); e.currentTarget.innerHTML = html;
  });
</script>
<input type="file" id="up" multiple accept="image/*">
<script>
  document.getElementById('up').addEventListener('change', e => document.body.dataset.files = [...e.target.files].map(f => f.name + ':' + f.size).join(','));
</script>
<div role="status" id="toast"></div>
<div id="list" style="height:300px;overflow:auto"></div>
<script>
  // A virtualised infinite list: keeps only the latest 20 cards in the DOM, adds 10 more per scroll, stops at 60.
  const list = document.getElementById('list'); let made = 0;
  function more(){ for(let i=0;i<10 && made<60;i++){ const d=document.createElement('div'); d.className='card'; d.style.height='60px';
    d.innerHTML='<b class="t">Riad '+made+'</b> <i class="p">'+(100+made)+' MAD</i>'; d.dataset.id=made; list.appendChild(d); made++; }
    while(list.children.length>20) list.removeChild(list.firstChild); }
  more(); list.addEventListener('scroll', () => { if (list.scrollTop + list.clientHeight >= list.scrollHeight - 5) more(); });
</script>`);

const port = 9300 + Math.floor(Math.random() * 500);
const proc = spawn(exe, ["--headless=new", `--remote-debugging-port=${port}`, `--user-data-dir=${join(dir, "profile")}`, "--no-first-run", "--disable-gpu", pathToFileURL(page).href], { stdio: "ignore" });

let ws, id = 0; const waiting = new Map();
const send = (method, params = {}) => new Promise((res) => { const i = ++id; waiting.set(i, res); ws.send(JSON.stringify({ id: i, method, params })); });
const evalJs = async (expression) => {
  const r = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
  if (r.result?.exceptionDetails) return { __error: r.result.exceptionDetails.exception?.description || r.result.exceptionDetails.text };
  return r.result?.result?.value;
};

let failed = 0;
const check = (name, ok, got) => { if (!ok) failed++; console.log(`${ok ? "PASS" : "FAIL"}  ${name}${ok ? "" : `  got: ${JSON.stringify(got)}`}`); };

try {
  let target;
  for (let i = 0; i < 50 && !target; i++) {
    await new Promise((r) => setTimeout(r, 200));
    try { target = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === "page"); } catch (_) {}
  }
  if (!target) throw new Error(`the browser did not open its debugging port ${port}`);
  ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((r, j) => { ws.onopen = r; ws.onerror = () => j(new Error("could not connect to the browser")); });
  ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && waiting.has(d.id)) { waiting.get(d.id)({ result: d.result, error: d.error }); waiting.delete(d.id); } };
  await evalJs("new Promise(r => document.readyState === 'complete' ? r() : addEventListener('load', r))");

  const boot = await evalJs(kit);
  check("kit loads and reports the page", boot?.kit === "ready" && boot.fileInputs === 1 && boot.editor === "contenteditable", boot);

  const v = await evalJs("__k.setValue('#name','the user'); document.getElementById('seen').textContent");
  check("setValue fires input events a framework sees", v === "the user", v);

  const c = await evalJs("JSON.stringify(__k.clickText('Save draft')) + '|' + document.body.dataset.saved");
  check("clickText finds a button inside a shadow root", /"ok":true/.test(c) && c.endsWith("|yes"), c);

  const miss = await evalJs("__k.clickText('Publish now')");
  check("clickText explains a miss instead of throwing", miss?.ok === false && /no visible element/.test(miss.error), miss);

  const rich = await evalJs("__k.setRich('<h2>Title</h2><ul><li>One</li><li>Two</li></ul><p><strong>Bold</strong> <a href=\"https://a.test\">a</a></p>')");
  check("setRich pastes HTML through the editor's paste handler", rich?.ok && rich.h2 === 1 && rich.li === 2 && rich.strong === 1 && rich.links?.[0] === "https://a.test", rich);

  const f = await evalJs("__k.setFiles('#up',[{name:'a.png',dataUrl:'data:image/png;base64,iVBORw0KGgo='},{name:'b.txt',text:'hi'}]); document.body.dataset.files");
  check("setFiles puts files into a file input in order", f === "a.png:8,b.txt:2", f);

  const col = await evalJs("__k.collect('.card', el => ({key: el.dataset.id, name: el.querySelector('.t').textContent, price: parseInt(el.querySelector('.p').textContent)}), {budgetMs: 15000, pauseMs: 150, scroller: '#list'})");
  const first = await evalJs("JSON.stringify(__k.slice(0,1)[0])");
  check("collect gathers all 60 rows from a virtualised list", col?.rows === 60 && col.finished, col);
  check("slice returns the first collected row", first === JSON.stringify({ key: "0", name: "Riad 0", price: 100 }), first);

  const toast = await evalJs("setTimeout(() => document.getElementById('toast').textContent = 'Draft saved', 300); __k.waitToast()");
  check("waitToast sees a status message", toast === "Draft saved", toast);

  const st = await evalJs("__k.state()");
  check("state reports url, dialogs and errors", typeof st?.url === "string" && Array.isArray(st.dialogs) && Array.isArray(st.requiredEmpty), st);

  // --editors: load the real TipTap and Quill from a CDN (needs internet) and check setRich on each.
  if (process.argv.includes("--editors")) {
    const html = "<h2>Title</h2><ul><li>One</li><li>Two</li></ul><p><strong>Bold</strong> <a href=\"https://a.test\">a</a></p>";
    for (const [name, setup] of [
      ["tiptap", `const {Editor} = await import('https://esm.sh/@tiptap/core@2'); const {default: StarterKit} = await import('https://esm.sh/@tiptap/starter-kit@2'); const {default: Link} = await import('https://esm.sh/@tiptap/extension-link@2');
        document.body.innerHTML = '<div id="t"></div>'; new Editor({element: document.getElementById('t'), extensions: [StarterKit, Link], content: '<p>old</p>'}); return 'ok';`],
      ["quill", `await new Promise((r, j) => { const s = document.createElement('script'); s.src = 'https://cdn.jsdelivr.net/npm/quill@2/dist/quill.js'; s.onload = r; s.onerror = () => j(new Error('quill cdn')); document.head.appendChild(s); });
        document.body.innerHTML = '<div id="q"></div>'; new Quill('#q'); return 'ok';`],
    ]) {
      const ok = await evalJs(`(async () => { ${setup} })()`);
      if (ok !== "ok") { check(`${name}: library loads from the CDN`, false, ok); continue; }
      await evalJs(kit);
      const r = await evalJs(`__k.setRich(${JSON.stringify(html)})`);
      check(`${name}: setRich uses the editor's API and keeps the structure`, r?.ok && r.kind === name && r.h2 === 1 && r.li === 2 && r.strong === 1 && r.links?.[0] === "https://a.test", r);
    }
  }
} catch (e) {
  failed++;
  console.log(`FAIL  harness: ${e.message}`);
} finally {
  try { ws?.close(); } catch (_) {}
  proc.kill();
  await new Promise((r) => setTimeout(r, 500));
  try { rmSync(dir, { recursive: true, force: true }); } catch (_) {}
}
console.log(failed ? `${failed} check(s) failed` : "all checks pass");
process.exit(failed ? 1 : 0);
