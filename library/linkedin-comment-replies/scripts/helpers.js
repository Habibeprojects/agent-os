// Paste once into javascript_tool on the post page (after a reload, paste again). Defines:
//   __audit()                  -> { threads, pending, doubles, noLink }  (who still needs a reply)
//   __reply(name, text, needle)-> opens that commenter's reply box, inserts text, checks it; does NOT post
//   __post()                   -> clicks the focused box's Reply button
//   __run([[name, first, customText?], ...]) -> reply+post each, stops at the first failure
// Set OWNER and LINK first. Tested on LinkedIn's 2026-10 layout: obfuscated class names, comments are
// [componentkey^="replaceableComment_urn:li:comment:"], replies are siblings indented ~40px, the page
// scrolls inside main#workspace, and Reply is an icon button labelled through aria-label.
// The block braces keep the consts local, so pasting twice on one page doesn't throw.
{
const OWNER = "the user Elhab";
const LINK = "https://example.com";

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const COMMENTS = '[componentkey^="replaceableComment_urn:li:comment:"]';
const label = (b) => ((b.getAttribute("aria-label") || "") + " " + b.innerText).trim();
const leftOf = (e) => {
  const a = e.querySelector('a[href*="/in/"],a[href*="/company/"]');
  return a ? Math.round(a.getBoundingClientRect().left) : 9999;
};
const authorOf = (e) =>
  ([...e.querySelectorAll("button")]
    .map((b) => b.getAttribute("aria-label") || "")
    .find((l) => l.startsWith("View more options for ")) || "")
    .replace(/^View more options for /, "")
    .replace(/[’']s? comment\.?$/, "")
    .replace(/’$/, "");
const bodyOf = (e) => {
  const lines = e.innerText.split("\n").map((s) => s.trim()).filter(Boolean);
  const ti = lines.findIndex((l) => /^(\d+[mhdw]|now)$/.test(l));
  return lines.slice(ti + 1).join(" ");
};
const submitFor = (ed) => {
  for (let n = ed, i = 0; n && i < 12; n = n.parentElement, i++) {
    const b = [...n.querySelectorAll("button")].find((x) => /^(Reply|Post|Save changes)$/.test(x.innerText.trim()));
    if (b) return b;
  }
  return null;
};

window.__commentEl = (name) =>
  [...document.querySelectorAll(COMMENTS)].find((e) => authorOf(e) === name || authorOf(e).startsWith(name));

window.__audit = () => {
  const rows = [...document.querySelectorAll(COMMENTS)].map((e) => ({ left: leftOf(e), name: authorOf(e), body: bodyOf(e) }));
  const minLeft = Math.min(...rows.map((r) => r.left));
  const threads = [];
  rows.forEach((r) => {
    if (r.left <= minLeft + 5) threads.push({ ...r, replies: [] });
    else if (threads.length) threads[threads.length - 1].replies.push(r);
  });
  const mine = (t) => t.replies.filter((r) => r.name === OWNER);
  return {
    threads: threads.length,
    pending: threads.filter((t) => t.name !== OWNER && !mine(t).length).map((t) => `${t.name} :: ${t.body.slice(0, 80)}`),
    doubles: threads.filter((t) => mine(t).length > 1).map((t) => t.name),
    noLink: threads.filter((t) => mine(t).length && !mine(t).some((r) => r.body.includes(LINK))).map((t) => t.name),
  };
};

window.__reply = async (name, text, needle) => {
  const el = window.__commentEl(name);
  if (!el) return { ok: false, why: `comment by "${name}" not found; check the exact name with __audit()` };
  const rb = [...el.querySelectorAll("button")].find((b) => /^Reply\b/.test(label(b)));
  if (!rb) return { ok: false, why: "no Reply button on that comment" };
  rb.scrollIntoView({ block: "center" });
  rb.click();
  await sleep(1500);
  const ed = [...document.querySelectorAll('[contenteditable="true"]')].find(
    (x) => el.compareDocumentPosition(x) & Node.DOCUMENT_POSITION_FOLLOWING
  );
  if (!ed) return { ok: false, why: "no reply editor opened after the comment" };
  const next = [...document.querySelectorAll(COMMENTS)].find(
    (x) => el.compareDocumentPosition(x) & Node.DOCUMENT_POSITION_FOLLOWING && leftOf(x) <= leftOf(el) + 5
  );
  if (next && !(ed.compareDocumentPosition(next) & Node.DOCUMENT_POSITION_FOLLOWING))
    return { ok: false, why: "the first editor after the comment belongs to another thread" };
  ed.focus();
  await sleep(400);
  const sel = window.getSelection();
  sel.selectAllChildren(ed);
  sel.collapseToEnd();
  const mention = ed.innerText.trim();
  document.execCommand("insertText", false, (mention ? " " : "") + text);
  await sleep(600);
  const now = ed.innerText;
  if (!now.includes(needle) || !now.includes(LINK)) return { ok: false, why: "text check failed", now: now.slice(0, 200) };
  const btn = submitFor(ed);
  if (!btn) return { ok: false, why: "no submit button near the editor" };
  if (btn.disabled) return { ok: false, why: "submit disabled: the editor did not register the text" };
  return { ok: true, now: now.slice(0, 160) };
};

window.__post = async () => {
  const btn = submitFor(document.activeElement);
  if (!btn || btn.disabled) return { ok: false, why: "no enabled submit button for the focused editor" };
  btn.click();
  await sleep(2500);
  return { ok: true };
};

window.__run = async (list) => {
  const out = [];
  for (const [name, first, custom] of list) {
    const text = custom || `Thanks ${first}! Here is the skill and how to install it: ${LINK}`;
    const needle = `Thanks ${first}!`;
    const r = await window.__reply(name, text, custom ? custom.slice(0, custom.indexOf("!") + 1) || needle : needle);
    if (!r.ok) { out.push({ name, ...r }); break; }
    const p = await window.__post();
    out.push({ name, posted: p.ok });
    if (!p.ok) break;
    await sleep(1500);
  }
  return out;
};
}
"helpers ready";
