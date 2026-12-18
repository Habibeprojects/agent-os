// browser-operator page kit. Paste the whole file into javascript_tool once per page load; it defines
// window.__k and returns a short summary. Every helper returns data that says what happened (never
// throws a bare error), so a failed step names what it looked for and what it found instead.
// Zero dependencies. Re-paste after any full navigation (the page's window is new).
(() => {
  const k = {};
  k.sleep = (ms) => new Promise((r) => setTimeout(r, ms));

  // Wait until fn() returns something truthy (polls every 200 ms). Returns the value or null on timeout.
  k.waitFor = async (fn, ms = 8000) => {
    const t0 = Date.now();
    while (Date.now() - t0 < ms) {
      try { const v = fn(); if (v) return v; } catch (_) {}
      await k.sleep(200);
    }
    return null;
  };

  k.visible = (el) => {
    if (!el || !el.isConnected) return false;
    const r = el.getBoundingClientRect();
    const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== "hidden" && s.display !== "none" && s.opacity !== "0";
  };

  // querySelectorAll that also walks open shadow roots and same-origin iframes.
  k.deepAll = (selector, root = document) => {
    const out = [];
    const walk = (node) => {
      try { out.push(...node.querySelectorAll(selector)); } catch (_) { return; }
      for (const el of node.querySelectorAll("*")) {
        if (el.shadowRoot) walk(el.shadowRoot);
        if (el.tagName === "IFRAME") { try { if (el.contentDocument) walk(el.contentDocument); } catch (_) {} }
      }
    };
    walk(root);
    return out;
  };
  k.deep = (selector, root) => k.deepAll(selector, root)[0] || null;

  // Visible elements whose own trimmed text equals (or matches) `text`. Last match first is often right
  // (menus and modals render after the page), so callers usually take .at(-1).
  k.byText = (text, { tag = "*", exact = true } = {}) => {
    const want = typeof text === "string" ? text.trim().toLowerCase() : null;
    return k.deepAll(tag).filter((el) => {
      if (!k.visible(el)) return false;
      const t = (el.innerText || el.textContent || "").trim();
      if (!t || t.length > 200) return false;
      if (want === null) return text.test(t);
      return exact ? t.toLowerCase() === want : t.toLowerCase().includes(want);
    }).filter((el, _, all) => !all.some((o) => o !== el && el.contains(o))); // innermost only
  };

  // Click the clickable ancestor of the last visible element with that text. Returns what was clicked.
  k.clickText = (text, opts = {}) => {
    const hits = k.byText(text, opts);
    if (!hits.length) return { ok: false, error: `no visible element with text "${text}"`, similar: k.byText(String(text).slice(0, 4), { exact: false }).slice(0, 5).map((e) => e.innerText.trim().slice(0, 40)) };
    const el = hits.at(-1);
    const target = el.closest("button,a,[role=button],[role=menuitem],[role=option],[role=tab],label,input,summary") || el;
    target.scrollIntoView({ block: "center" });
    target.click();
    return { ok: true, clicked: target.tagName.toLowerCase(), text: (target.innerText || "").trim().slice(0, 60), matches: hits.length };
  };

  // Set a React/Vue/Angular controlled <input>/<textarea>/<select> so the framework sees the change.
  k.setValue = (el, value) => {
    if (typeof el === "string") el = k.deep(el);
    if (!el) return { ok: false, error: "input not found" };
    el.focus();
    const proto = el.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : el.tagName === "SELECT" ? HTMLSelectElement.prototype : HTMLInputElement.prototype;
    if (el.type === "checkbox" || el.type === "radio") {
      if (el.checked !== !!value) el.click();
      return { ok: true, checked: el.checked };
    }
    Object.getOwnPropertyDescriptor(proto, "value").set.call(el, value);
    el.dispatchEvent(new Event("input", { bubbles: true }));
    el.dispatchEvent(new Event("change", { bubbles: true }));
    el.dispatchEvent(new Event("blur", { bubbles: true }));
    return { ok: el.value === String(value), value: el.value };
  };

  // Find the rich-text editor on the page and say which kind it is. With several (a title field and a body),
  // the largest visible one wins; pass a root (e.g. the form or dialog) to choose another.
  k.editor = (root = document) => {
    const cands = k.deepAll("[contenteditable=true],.ProseMirror,.ql-editor,[data-lexical-editor],.ck-editor__editable,.DraftEditor-root,[data-slate-editor]", root)
      .filter((el) => k.visible(el))
      .sort((a, b) => { const ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect(); return rb.width * rb.height - ra.width * ra.height; });
    for (const el of cands) {
      if (el.editor && el.editor.commands) return { kind: "tiptap", el, api: el.editor };
      if (el.pmViewDesc || el.classList.contains("ProseMirror")) return { kind: "prosemirror", el, api: el.pmViewDesc?.view || null };
      if (el.__lexicalEditor) return { kind: "lexical", el, api: el.__lexicalEditor };
      const q = el.closest(".ql-container");
      const quill = q && (q.__quill || (window.Quill && window.Quill.find && window.Quill.find(q)));
      if (quill && quill.clipboard) return { kind: "quill", el, api: quill };
      if (el.ckeditorInstance) return { kind: "ckeditor5", el, api: el.ckeditorInstance };
      if (el.closest(".DraftEditor-root")) return { kind: "draftjs", el, api: null };
      if (el.hasAttribute("data-slate-editor")) return { kind: "slate", el, api: null };
      if (el.isContentEditable) return { kind: "contenteditable", el, api: null };
    }
    if (window.tinymce?.activeEditor) { const t = window.tinymce.activeEditor; return { kind: "tinymce", el: t.getBody(), api: t }; }
    return null;
  };

  // Paste HTML the way a user would: the editor's own paste handler parses it into real nodes.
  k.pasteHtml = (el, html, text) => {
    el.focus();
    const dt = new DataTransfer();
    dt.setData("text/html", html);
    dt.setData("text/plain", text || html.replace(/<[^>]+>/g, " "));
    const ev = new ClipboardEvent("paste", { clipboardData: dt, bubbles: true, cancelable: true });
    el.dispatchEvent(ev);
    return ev.defaultPrevented; // true = the editor handled it
  };

  // Replace (or append) the editor's content with HTML using its own API when known, else a synthetic paste.
  k.setRich = async (html, { append = false, root = document } = {}) => {
    const ed = k.editor(root);
    if (!ed) return { ok: false, error: "no rich-text editor found (looked for contenteditable, ProseMirror, Quill, Lexical, CKEditor, Draft.js, TinyMCE)" };
    const { kind, el, api } = ed;
    try {
      if (kind === "tiptap") { append ? api.commands.insertContent(html) : api.commands.setContent(html, true); }
      else if (kind === "quill") { if (!append) api.setText(""); api.clipboard.dangerouslyPasteHTML(append ? api.getLength() : 0, html, "user"); }
      else if (kind === "ckeditor5") {
        if (append) api.model.insertContent(api.data.toModel(api.data.processor.toView(html)), api.model.document.selection);
        else api.setData(html);
      }
      else if (kind === "tinymce") { append ? api.insertContent(html) : api.setContent(html); api.fire("change"); }
      else {
        // prosemirror (no tiptap), lexical, draftjs, plain contenteditable: select all (unless appending) and paste.
        el.focus();
        if (!append) { const r = document.createRange(); r.selectNodeContents(el); const s = getSelection(); s.removeAllRanges(); s.addRange(r); }
        const handled = k.pasteHtml(el, html);
        if (!handled) return { ok: false, kind, error: "the editor ignored the synthetic paste; use the real clipboard (Windows-MCP Clipboard set + ctrl+v) or type it" };
      }
    } catch (e) {
      return { ok: false, kind, error: `${e.name}: ${e.message}` };
    }
    await k.sleep(400);
    return { ok: true, kind, ...k.richStats(el) };
  };

  // Counts that prove the structure survived (compare with the source before saving).
  k.richStats = (el = k.editor()?.el) => el ? {
    chars: (el.innerText || "").length,
    h1: el.querySelectorAll("h1").length, h2: el.querySelectorAll("h2").length, h3: el.querySelectorAll("h3").length,
    li: el.querySelectorAll("li").length, strong: el.querySelectorAll("strong,b").length,
    links: [...el.querySelectorAll("a[href]")].map((a) => a.getAttribute("href")),
    imgs: el.querySelectorAll("img").length,
  } : null;

  // Put files into an <input type=file> (works where the page can't open a picker for us).
  // files: [{ name, dataUrl }] or [{ name, text, type }]
  k.toFile = (f) => {
    if (f.text != null) return new File([f.text], f.name, { type: f.type || "text/plain" });
    const [head, b64] = f.dataUrl.split(",");
    const bin = atob(b64); const u = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
    return new File([u], f.name, { type: head.match(/data:(.*?);/)[1] });
  };
  k.setFiles = (input, files) => {
    if (typeof input === "string") input = k.deep(input);
    if (!input) return { ok: false, error: "file input not found", inputs: k.deepAll("input[type=file]").map((i) => i.accept || "*") };
    const dt = new DataTransfer();
    for (const f of files) dt.items.add(f instanceof File ? f : k.toFile(f));
    input.files = dt.files;
    input.dispatchEvent(new Event("input", { bubbles: true }));
    input.dispatchEvent(new Event("change", { bubbles: true }));
    return { ok: true, count: input.files.length, names: [...input.files].map((f) => f.name) };
  };
  // Drop files onto a drop zone (for uploaders with no reachable input).
  k.dropFiles = (zone, files) => {
    if (typeof zone === "string") zone = k.deep(zone);
    if (!zone) return { ok: false, error: "drop zone not found" };
    const dt = new DataTransfer();
    for (const f of files) dt.items.add(f instanceof File ? f : k.toFile(f));
    for (const type of ["dragenter", "dragover", "drop"]) zone.dispatchEvent(new DragEvent(type, { dataTransfer: dt, bubbles: true, cancelable: true }));
    return { ok: true, count: files.length };
  };

  // Collect rows while scrolling (survives virtualised lists that remove old nodes). Runs for at most
  // `budgetMs` (keep under the tool's ~45 s limit), keeps state in window.__k.rows, and can be called again.
  // extract(cardEl) -> object with a stable `key`, or null. moreText: a "Load more" button's text to click.
  // It also fires scroll events and scrolls the last card into view, for lists driven by IntersectionObserver.
  k.rows = k.rows || new Map();
  k.collect = async (cardSelector, extract, { budgetMs = 30000, pauseMs = 1500, idleRounds = 4, scroller = null, moreText = null } = {}) => {
    const t0 = Date.now(); let still = 0; let last = k.rows.size;
    const box = scroller ? k.deep(scroller) : document.scrollingElement;
    while (Date.now() - t0 < budgetMs) {
      const cards = k.deepAll(cardSelector);
      for (const el of cards) {
        try { const r = extract(el); if (r && r.key != null && !k.rows.has(r.key)) k.rows.set(r.key, r); } catch (_) {}
      }
      if (k.rows.size === last) { if (++still >= idleRounds) break; } else { still = 0; last = k.rows.size; }
      if (moreText) { const b = k.byText(moreText, { exact: false }).at(-1); if (b) (b.closest("button,a,[role=button]") || b).click(); }
      cards.at(-1)?.scrollIntoView({ block: "end" });
      box.scrollBy(0, Math.max(400, box.clientHeight * 0.9));
      (scroller ? box : window).dispatchEvent(new Event("scroll"));
      await k.sleep(pauseMs);
    }
    return { rows: k.rows.size, finished: still >= idleRounds, ms: Date.now() - t0 };
  };
  // Take a slice of collected rows (to pass out in chunks small enough for one tool result).
  k.slice = (from = 0, n = 100) => [...k.rows.values()].slice(from, from + n);

  // Wait for a toast/snackbar/alert text to appear (e.g. "Saved", "Page updated").
  k.waitToast = (re = /saved|updated|success|published|created/i, ms = 8000) =>
    k.waitFor(() => k.deepAll("[role=status],[role=alert],.toast,.snackbar,[class*=toast],[class*=notification],[aria-live]").map((e) => e.innerText.trim()).find((t) => re.test(t)), ms);

  // What's on the page that matters before acting: dialogs, required empties, visible errors.
  k.state = () => ({
    url: location.href, title: document.title,
    dialogs: k.deepAll("[role=dialog],[aria-modal=true],dialog[open]").filter(k.visible).map((d) => (d.getAttribute("aria-label") || d.innerText).trim().slice(0, 80)),
    errors: k.deepAll("[role=alert],[aria-invalid=true],.error,[class*=error]").filter(k.visible).map((e) => (e.innerText || e.name || "").trim().slice(0, 80)).filter(Boolean).slice(0, 8),
    requiredEmpty: k.deepAll("input[required],textarea[required],select[required]").filter((i) => k.visible(i) && !i.value).map((i) => i.name || i.id || i.placeholder || i.getAttribute("aria-label")).slice(0, 10),
    iframes: [...document.querySelectorAll("iframe")].map((f) => { try { return f.contentDocument ? "same-origin:" + (f.src || "about:blank").slice(0, 60) : "cross-origin:" + f.src.slice(0, 60); } catch (_) { return "cross-origin:" + (f.src || "").slice(0, 60); } }).slice(0, 8),
  });

  // Site data the page already loaded (read-only): Next.js, Nuxt, JSON-LD.
  k.pageData = () => {
    const next = document.getElementById("__NEXT_DATA__");
    const ld = [...document.querySelectorAll('script[type="application/ld+json"]')].map((s) => { try { return JSON.parse(s.textContent); } catch (_) { return null; } }).filter(Boolean);
    return {
      next: next ? { buildId: JSON.parse(next.textContent).buildId, pagePropsKeys: Object.keys(JSON.parse(next.textContent).props?.pageProps || {}) } : null,
      nuxt: !!window.__NUXT__, apollo: !!window.__APOLLO_STATE__, jsonLd: ld.map((x) => x["@type"] || (Array.isArray(x) ? "array" : "object")),
    };
  };

  window.__k = k;
  const ed = k.editor();
  return { kit: "ready", editor: ed ? ed.kind : null, fileInputs: k.deepAll("input[type=file]").length, ...k.pageData() };
})();
