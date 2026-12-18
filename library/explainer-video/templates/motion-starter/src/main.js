// Motion-graphics film engine: one paused GSAP timeline + a per-frame function, both driven by seek(t).
// Content comes from story.js; beat times come from the measured voice timing (timing.json), so picture follows voice.
// Rule: everything is a pure function of t (no CSS transitions, no timers), so every render is frame-identical.
import gsap from "gsap";
import "@fontsource/inter/500.css"; import "@fontsource/inter/600.css"; import "@fontsource/inter/700.css";
import "@fontsource/plus-jakarta-sans/700.css"; import "@fontsource/plus-jakarta-sans/800.css";
import "./style.css";
import timing from "@timing";   // see vite.config.js: the project's voiceover/timing.json when it exists
import S from "./story.js";

const W = 1080, H = 1080, CX = W / 2, CY = H / 2;
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const stage = $("#stage");
const el = (html) => { const d = document.createElement("div"); d.innerHTML = html.trim(); return d.firstElementChild; };
const add = (html, parent = stage) => parent.appendChild(el(html));

// ---------- validate the story against the timing (errors name what exists) ----------
const L = Object.fromEntries(timing.lines.map((l) => [l.id, l]));
const TOTAL = timing.total;
const problems = [];
const line = (id, where) => { if (!L[id]) problems.push(`${where}: line "${id}" is not in timing.json (it has: ${Object.keys(L).join(", ")})`); return L[id] || { start: 0, end: 0 }; };
const HELPERS = S.helpers;
const HID = Object.fromEntries(HELPERS.map((h) => [h.id, h]));
if (HELPERS.length < 3 || HELPERS.length > 6) problems.push(`helpers: ${HELPERS.length} given, the layout fits 3-6`);
S.cards.forEach((c, i) => { if (!HID[c.helper]) problems.push(`cards[${i}]: helper "${c.helper}" not in helpers (${HELPERS.map((h) => h.id).join(", ")})`); });
const KINDS = ["plan", "stack", "toggles", "chips", "code"];
S.cards.forEach((c, i) => { if (!KINDS.includes(c.kind)) problems.push(`cards[${i}]: kind "${c.kind}" unknown (use ${KINDS.join(", ")})`); });
const Lhook = line(S.hook.line, "hook"), Lprompt = line(S.prompt.line, "prompt"), Lreply = line(S.reply.line, "reply"),
  Llist = line(S.list.line, "list"), Lfin = line(S.finale.line, "finale"), Lend = line(S.end.line, "end");
const Lcards = S.cards.map((c, i) => line(c.line, `cards[${i}]`));
if (problems.length) {
  stage.innerHTML = `<pre style="position:absolute;inset:40px;white-space:pre-wrap;font:22px/1.4 monospace;color:#B91C1C">story.js problems:\n\n${problems.join("\n")}</pre>`;
  throw new Error("story.js problems:\n" + problems.join("\n"));
}

// ---------- theme ----------
const root = document.documentElement.style;
Object.entries({ bg: "--bg", ink: "--ink", muted: "--muted", line: "--line", accent: "--accent", accentInk: "--accent-ink" })
  .forEach(([k, v]) => S.theme[k] && root.setProperty(v, S.theme[k]));

// ---------- mascots ----------
const ITEM = {
  check: `<rect x="78" y="10" width="30" height="34" rx="6" fill="#fff" stroke="#0E0E10" stroke-width="3"/><path d="M85 27l5 5 10-11" stroke="#0E0E10" stroke-width="3.5" fill="none" stroke-linecap="round"/>`,
  lens: `<circle cx="92" cy="24" r="12" fill="#fff" stroke="#0E0E10" stroke-width="4"/><path d="M101 33l9 9" stroke="#0E0E10" stroke-width="5" stroke-linecap="round"/>`,
  clock: `<circle cx="94" cy="26" r="15" fill="#fff" stroke="#0E0E10" stroke-width="3.5"/><path d="M94 18v9l6 4" stroke="#0E0E10" stroke-width="3.5" fill="none" stroke-linecap="round"/>`,
  book: `<path d="M82 10h24v34l-12-8-12 8z" fill="#fff" stroke="#0E0E10" stroke-width="3.5" stroke-linejoin="round"/>`,
  star: `<path d="M94 8l5 11 12 1-9 8 3 12-11-6-11 6 3-12-9-8 12-1z" fill="#FFD84D" stroke="#0E0E10" stroke-width="3" stroke-linejoin="round"/>`,
  bolt: `<path d="M98 6L82 30h11l-5 18 17-26H94z" fill="#FFD84D" stroke="#0E0E10" stroke-width="3" stroke-linejoin="round"/>`,
  chat: `<path d="M78 12h32a6 6 0 0 1 6 6v16a6 6 0 0 1-6 6H92l-9 7v-7h-5a6 6 0 0 1-6-6V18a6 6 0 0 1 6-6z" fill="#fff" stroke="#0E0E10" stroke-width="3"/>`,
  chart: `<rect x="78" y="10" width="34" height="34" rx="6" fill="#fff" stroke="#0E0E10" stroke-width="3"/><path d="M85 36V27M95 36V19M105 36V24" stroke="#0E0E10" stroke-width="4" stroke-linecap="round"/>`,
};
let gid = 0;
function mascot(color, item = "", wings = false) {
  const g = `g${gid++}`;
  return `<svg viewBox="0 0 120 120" width="100%" height="100%" style="overflow:visible">
  <defs><radialGradient id="${g}" cx="34%" cy="28%" r="75%"><stop offset="0" stop-color="#fff" stop-opacity=".55"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/></radialGradient></defs>
  <ellipse cx="60" cy="112" rx="30" ry="5" fill="#000" opacity=".10"/>
  ${wings ? `<path d="M18 52c-14-10-20-2-16 8 3 8 12 10 20 8z" fill="var(--accent)" stroke="#0E0E10" stroke-width="3"/><path d="M102 52c14-10 20-2 16 8-3 8-12 10-20 8z" fill="var(--accent)" stroke="#0E0E10" stroke-width="3"/>` : ""}
  <path d="M60 16c25 0 42 19 42 45 0 26-18 45-42 45S18 87 18 61c0-26 17-45 42-45z" fill="${color}"/>
  <path d="M60 16c25 0 42 19 42 45 0 26-18 45-42 45S18 87 18 61c0-26 17-45 42-45z" fill="url(#${g})"/>
  <ellipse cx="48" cy="56" rx="7.5" ry="11" fill="#fff"/><ellipse cx="72" cy="56" rx="7.5" ry="11" fill="#fff"/>
  <ellipse cx="49.5" cy="52" rx="2.4" ry="3.2" fill="${color}" opacity=".35"/><ellipse cx="73.5" cy="52" rx="2.4" ry="3.2" fill="${color}" opacity=".35"/>
  ${ITEM[item] || ""}</svg>`;
}
const hero = () => mascot(S.hero.color, "", S.hero.wings);
const hm = (h) => mascot(h.color, h.item);
const N = HELPERS.length;
for (const o of [S.reply, S.recap, S.app]) for (const k in o) if (typeof o[k] === "string") o[k] = o[k].replaceAll("{n}", N);   // "{n} helpers"
const rowX = (i, spacing, size) => CX - ((N - 1) * spacing) / 2 - size / 2 + i * spacing;   // centred row of helpers

// ---------- sound cues (read by motion_render.mjs --cues) ----------
const CUES = [];
const cue = (name, at, volume) => CUES.push({ name, at: +at.toFixed(3), volume });

// ---------- layers ----------
const headHtml = S.hook.headline.split("/").map((part) => part.trim().split(/\s+/).map((tok) => {
  const logo = tok.startsWith("@"); tok = tok.replace(/^@/, "");
  const acc = tok.startsWith("*"); tok = tok.replace(/^\*/, "");
  return `<span class="w${acc ? " acc" : ""}">${logo ? '<span class="logo-slot"></span>' : ""}${tok}</span>`;
}).join("")).join("<br>");
const hook = add(`<div id="hook" class="layer"><h1 class="display">${headHtml}</h1><div id="heroBlob">${hero()}</div><div class="helpers-row"></div></div>`);
const row = $(".helpers-row", hook);
HELPERS.forEach((h, i) => { const d = add(`<div class="helper">${hm(h)}</div>`, row); d.style.left = `${rowX(i, 160, 130)}px`; d.style.top = `${i % 2 ? 30 : 0}px`; });

const tunnel = add(`<div id="tunnel" class="layer"><div id="world"></div></div>`);
const world = $("#world", tunnel);
const DEPTH = 4200;
["rotateY(90deg) translateZ(-700px)", "rotateY(-90deg) translateZ(-700px)", "rotateX(90deg) translateZ(-700px)", "rotateX(-90deg) translateZ(-700px)"]
  .forEach((t) => { const w = add(`<div class="wall"></div>`, world); w.style.transform = `translateZ(${-DEPTH / 2}px) ${t}`; w.style.width = w.style.height = `${DEPTH + 1400}px`; w.style.left = w.style.top = `${-(DEPTH + 1400) / 2}px`; });
const FLY = [];
const rnd = (() => { let s = 7; return () => (s = (s * 16807) % 2147483647) / 2147483647; })();   // seeded: same film every render
for (let i = 0; i < 34; i++) {
  const kind = i % 3 === 0 ? "word" : i % 3 === 1 ? "mascot" : "ui";
  const z = -300 - i * (DEPTH / 34) - rnd() * 60;
  const ang = rnd() * Math.PI * 2, r = 240 + rnd() * 330;
  let node;
  if (kind === "word") node = add(`<div class="fly word">${S.tunnelWords[(i / 3 | 0) % S.tunnelWords.length]}</div>`, world);
  else if (kind === "mascot") node = add(`<div class="fly" style="width:170px;height:170px">${hm(HELPERS[i % N])}</div>`, world);
  else node = add(`<div class="fly ui"><i></i><i class="c"></i><i></i><i style="width:70%"></i></div>`, world);
  FLY.push({ node, x: Math.cos(ang) * r, y: Math.sin(ang) * r * 0.85, z, rot: (rnd() - 0.5) * 30 });
}

const promptHtml = S.prompt.mention && S.prompt.text.startsWith(S.prompt.mention)
  ? `<span class="mention">${S.prompt.mention}</span>${S.prompt.text.slice(S.prompt.mention.length)}` : S.prompt.text;
const chat2d = add(`<div id="chat2d" class="layer">
  <div class="bubble-user">${promptHtml}</div>
  <div class="composer"><div class="ph"><span class="typed"></span><span class="caret"></span><span class="pht">${S.prompt.placeholder}</span></div><div class="send">↑</div></div>
  <div class="reply"><div class="av">${hero()}</div><div class="txt"></div></div>
  <div class="status">${S.reply.status.map((s) => `<div><span class="ok">✓</span>${s}</div>`).join("")}<div>${S.reply.working}</div></div>
  <div class="minis">${HELPERS.map((h) => `<div>${hm(h)}</div>`).join("")}</div></div>`);

const list = add(`<div id="list" class="layer"><div class="search">${S.list.search}</div></div>`);
const ITEMS = HELPERS.map((h) => add(`<div class="item"><div class="m">${hm(h)}</div><div><div class="nm">${h.name}</div><div class="ds">${h.ds}</div></div><div class="ready">${S.list.badge}</div></div>`, list));

const recap = add(`<div id="recap" class="layer"><h2 class="display">${S.recap.title}</h2><h3 class="display">${S.recap.sub}</h3><div class="row"></div></div>`);
HELPERS.forEach((h, i) => { const d = add(`<div class="helper">${hm(h)}</div>`, $(".row", recap)); d.style.left = `${rowX(i, 155, 130)}px`; });

const appWrap = add(`<div id="appWrap" class="layer"><div id="app">
  <div class="side"><div class="lights"><i></i><i></i><i></i></div><div class="srch">Search</div>
    <div class="ch on"><div class="a">${hero()}</div><div><div class="t">${S.app.thread}</div><div class="s">${S.app.threadSub}</div></div></div>
    ${HELPERS.map((h) => `<div class="ch"><div class="a">${hm(h)}</div><div><div class="t">${h.short}</div><div class="s">${h.ds.split(" ").slice(0, 3).join(" ")}…</div></div></div>`).join("")}
  </div>
  <div class="main"><div class="head">${S.app.head} <span class="sub">${S.app.headSub}</span></div><div class="msgs"></div><div class="compose">${S.app.compose}</div></div>
</div></div>`);
const app = $("#app", appWrap), msgs = $(".msgs", appWrap);
const who = (h) => `<div class="who"><div class="a">${hm(h)}</div><b>${h.short}</b> · just now</div>`;

// Card kinds: build(card, helper) -> html; animate(slide, t, card, helper) adds tweens and cues at time t (the line start).
const CARD = {
  plan: {
    build: (c, h) => `<div class="card"><div class="ttl">${c.title} <span class="pill-s">${c.badge || ""}</span></div>
      ${c.rows.map(([k, v, s]) => `<div class="prow"><span class="k">${k}</span><span class="v">${v}</span><span class="st ${/^(done|✓)/i.test(s) ? "" : "todo"}">${s}</span></div>`).join("")}
      <div class="bar"><i style="background:${h.color}"></i></div></div>`,
    animate: (s, t, c) => { gsap.set($$(".prow", s), { autoAlpha: 0, x: -14 });
      tl.to($$(".prow", s), { autoAlpha: 1, x: 0, duration: 0.3, stagger: 0.16 }, t + 0.35);
      tl.to($(".bar i", s), { width: `${Math.round((c.progress ?? 0.25) * 100)}%`, duration: 1.2, ease: "power2.out" }, t + 0.35 + c.rows.length * 0.16); },
  },
  stack: {
    build: (c) => `<div class="fan">${c.pages.map(([a, b, tt]) => `<div class="page"><div class="img" style="background:linear-gradient(135deg,${a},${b})"></div><div class="tt">${tt}</div><i></i><i style="width:80%"></i><i style="width:60%"></i></div>`).join("")}</div>
      <div class="chips">${(c.chips || []).map((x) => `<div class="chip">${x}</div>`).join("")}</div>`,
    animate: (s, t) => { const pages = $$(".page", s), m = (pages.length - 1) / 2;
      pages.forEach((p, i) => gsap.set(p, { z: -i * 4, autoAlpha: 0, y: 30 }));
      tl.to(pages, { autoAlpha: 1, y: 0, duration: 0.3, stagger: 0.06 }, t + 0.1);
      pages.forEach((p, i) => tl.to(p, { x: (i - m) * 74, rotateY: (i - m) * -14, rotateZ: (i - m) * 2.5, duration: 0.9, ease: "power3.out" }, t + 0.55));
      cue("whoosh", t + 0.5, 0.3);
      gsap.set($$(".chip", s), { autoAlpha: 0, y: 14 }); tl.to($$(".chip", s), { autoAlpha: 1, y: 0, duration: 0.35, stagger: 0.25 }, t + 1.5); },
  },
  toggles: {
    build: (c) => `<div class="card"><div class="ttl">${c.title} <span class="pill-s">${c.badge || ""}</span></div>
      ${c.rows.map(([w, x]) => `<div class="cron"><span class="when">${w}</span><span class="what">${x}</span><span class="tog"><i></i></span></div>`).join("")}</div>
      ${c.toast ? `<div class="toast"><div class="a">${hero()}</div><div><div class="tg">${c.toast.from}</div><div class="bd">${c.toast.text}</div></div></div>` : ""}`,
    animate: (s, t, c) => { const rows = $$(".cron", s), toast = $(".toast", s);
      gsap.set(rows, { autoAlpha: 0, x: -14 }); tl.to(rows, { autoAlpha: 1, x: 0, duration: 0.3, stagger: 0.2 }, t + 0.25);
      rows.forEach((r, i) => { const ti = t + 0.9 + i * 0.3; tl.to($(".tog", r), { backgroundColor: "#22C55E", duration: 0.2 }, ti); tl.to($(".tog i", r), { x: 18, duration: 0.2 }, ti); cue("pop", ti, 0.2); });
      if (toast) { gsap.set(toast, { y: -160, autoAlpha: 0 }); tl.to(toast, { y: 0, autoAlpha: 1, duration: 0.5, ease: "back.out(1.6)" }, t + 2.0); cue("chime", t + 2.0, 0.45); } },
  },
  chips: {
    build: (c) => `<div class="chips">${c.chips.map((x) => `<div class="chip">${x}</div>`).join("")}</div>`,
    animate: (s, t) => { const ch = $$(".chip", s);
      gsap.set(ch, { scale: 0.4, autoAlpha: 0 }); tl.to(ch, { scale: 1, autoAlpha: 1, duration: 0.4, ease: "back.out(2.2)", stagger: 0.22 }, t + 0.3);
      ch.forEach((_, i) => cue("pop", t + 0.3 + i * 0.22, 0.25)); },
  },
  code: {
    build: (c) => `<div class="card"><div class="code">${c.code.join("<br>")}</div>${c.counter ? `<div class="used">${c.counter.label.replace("{n}", `<span class="n">${c.counter.from}</span>`)}</div>` : ""}</div>`,
    animate: (s, t, c) => { gsap.set($(".card", s), { autoAlpha: 0, y: 20 }); tl.to($(".card", s), { autoAlpha: 1, y: 0, duration: 0.45 }, t + 0.3);
      if (c.counter) { const n = $(".n", s), o = { v: c.counter.from }, steps = Math.max(1, c.counter.to - c.counter.from);
        tl.to(o, { v: c.counter.to, duration: 1.4, ease: `steps(${steps})`, onUpdate: () => { n.textContent = Math.round(o.v); } }, t + 1.4); } },
  },
};
const SLIDES = S.cards.map((c) => { const h = HID[c.helper];
  return add(`<div class="slide">${who(h)}<div class="say">${c.say}</div>${CARD[c.kind].build(c, h)}</div>`, msgs); });

const grid = add(`<div id="grid" class="layer"></div>`);
const CELLS = [];
for (let r = -2; r <= 2; r++) for (let c = -2; c <= 2; c++) { if (!r && !c) continue; const d = add(`<div class="cell"><div class="side2"></div><div style="margin-left:90px"><i></i><i class="s"></i><i></i><i></i><i class="s"></i><i></i></div></div>`, grid); CELLS.push({ d, r, c }); }
const burst = add(`<div id="burst" class="layer"></div>`);
const PARTS = [];
for (let i = 0; i < 150; i++) { const d = add(`<div class="p"></div>`, burst); d.style.background = HELPERS[i % N].color; PARTS.push({ d, arm: i % 10, ring: Math.floor(i / 10) }); }
const core = add(`<div style="position:absolute;left:${CX}px;top:${CY}px;width:180px;height:180px;margin:-90px 0 0 -90px">${hero()}</div>`, burst);
const finale = add(`<div id="finale" class="layer"><div class="row"></div><h2 class="display">${S.finale.title}</h2><div class="with">${S.finale.sub || ""}</div></div>`);
HELPERS.forEach((h, i) => { const d = add(`<div class="helper" style="width:84px;height:84px">${hm(h)}</div>`, $(".row", finale)); d.style.left = `${rowX(i, 92, 84)}px`; });
const end = add(`<div id="end" class="layer"><div class="lock"><div class="b">${hero()}</div><span class="display">${S.end.brand}</span></div>
  <div class="btn">${S.end.button}</div><div class="fine">${S.end.fine || ""}</div></div>`);
const cap = add(`<div id="cap"><span></span></div>`);
if (S.pill) add(`<div id="pill">${S.pill}</div>`);

// ---------- timeline ----------
const tl = gsap.timeline({ paused: true, defaults: { ease: "power3.out" } });
gsap.set([tunnel, chat2d, list, recap, appWrap, grid, burst, finale, end], { autoAlpha: 0 });
const show = (n, t) => tl.set(n, { autoAlpha: 1 }, t);
function typeText(node, text, t, d) { const o = { n: 0 }; node.textContent = ""; tl.to(o, { n: text.length, duration: d, ease: "none", onUpdate: () => { node.textContent = text.slice(0, Math.round(o.n)); } }, t); }

// 1. hook: hero pops, headline blurs in word by word, hero flies into the logo slot, helpers pop and bob
const blob = $("#heroBlob", hook), wordsEl = $$("h1 .w", hook), helpers = $$(".helper", row), slot = $(".logo-slot", hook);
gsap.set(wordsEl, { autoAlpha: 0, y: 30, filter: "blur(14px)" }); gsap.set(blob, { scale: 0 }); gsap.set(helpers, { scale: 0, y: 40 });
tl.to(blob, { scale: 1.15, duration: 0.35, ease: "back.out(3)" }, 0.05).to(blob, { scale: 1, duration: 0.25 }, 0.4); cue("pop", 0.05, 0.55);
const rel = (axis) => () => { const r = slot.getBoundingClientRect(), s = stage.getBoundingClientRect(); return axis === "x" ? r.left - s.left + 32 - CX : r.top - s.top + 32 - CY; };
if (slot) tl.to(blob, { duration: 0.7, ease: "power3.inOut", x: rel("x"), y: rel("y"), scale: 64 / 220 }, 0.75);
else tl.to(blob, { scale: 0, duration: 0.4, ease: "back.in(2)" }, 0.75);
tl.to(wordsEl, { autoAlpha: 1, y: 0, filter: "blur(0px)", duration: 0.55, stagger: 0.07 }, 0.75);
tl.to(helpers, { scale: 1, y: 0, duration: 0.55, ease: "back.out(2.6)", stagger: 0.13 }, 1.7); helpers.forEach((_, i) => cue("pop", 1.7 + i * 0.13, 0.35));
helpers.forEach((h, i) => tl.to(h, { y: -10, duration: 0.6, ease: "sine.inOut", yoyo: true, repeat: 2 }, 2.4 + i * 0.1));
const tRush = Lhook.end + 0.55;
tl.to(hook, { scale: 3.2, filter: "blur(22px)", autoAlpha: 0, duration: 0.5, ease: "power3.in" }, tRush); cue("whoosh", tRush - 0.1, 0.7);

// 2. tunnel: camera dollies down a corridor of words, mascots and UI scraps
const tTun = tRush + 0.3, tTunEnd = Lprompt.start - 0.15;
show(tunnel, tTun); tl.fromTo(tunnel, { autoAlpha: 0 }, { autoAlpha: 1, duration: 0.2 }, tTun); cue("whoosh", tTun + 0.3, 0.45);
const cam = { z: 0 };
tl.to(cam, { z: DEPTH - 200, duration: Math.max(0.6, tTunEnd - tTun), ease: "power2.inOut" }, tTun);
tl.to(tunnel, { autoAlpha: 0, filter: "blur(12px)", duration: 0.35 }, tTunEnd - 0.3);

// 3. prompt types itself and is sent
const typed = $(".typed", chat2d), pht = $(".pht", chat2d), comp = $(".composer", chat2d), ub = $(".bubble-user", chat2d);
const rep = $(".reply", chat2d), repTxt = $(".txt", rep), stat = $(".status", chat2d), minis = $$(".minis > div", chat2d);
gsap.set([ub, rep, stat], { autoAlpha: 0 }); gsap.set(minis, { scale: 0 }); gsap.set($$(".status > div", chat2d), { autoAlpha: 0, x: -20 });
show(chat2d, tTunEnd - 0.35);
tl.fromTo(comp, { scale: 0.6, filter: "blur(16px)", autoAlpha: 0 }, { scale: 1, filter: "blur(0px)", autoAlpha: 1, duration: 0.55 }, tTunEnd - 0.35);
const tType = Lprompt.start + 0.1, typeDur = Math.min(1.9, Math.max(0.8, S.prompt.text.length * 0.042));
tl.set(pht, { display: "none" }, tType);
typeText(typed, S.prompt.text, tType, typeDur); cue("typing", tType, 0.35);
const tSend = tType + typeDur + 0.15;
tl.to($(".send", chat2d), { scale: 0.85, duration: 0.08, yoyo: true, repeat: 1 }, tSend); cue("swoosh", tSend, 0.5);
tl.set(typed, { textContent: "" }, tSend + 0.1);
tl.fromTo(ub, { autoAlpha: 0, y: 140, scale: 0.9 }, { autoAlpha: 1, y: 0, scale: 1, duration: 0.5 }, tSend + 0.1);
tl.to(comp, { y: 330, autoAlpha: 0, duration: 0.5, ease: "power2.in" }, tSend + 0.15);
// 3b. the agent replies, status lines tick, mini helpers pop
const tRep = Lreply.start - 0.1;
tl.fromTo(rep, { autoAlpha: 0, y: 30 }, { autoAlpha: 1, y: 0, duration: 0.4 }, tRep); cue("chime", tRep, 0.35);
typeText(repTxt, S.reply.text, tRep + 0.2, Math.min(1.6, S.reply.text.length * 0.026));
tl.set(stat, { autoAlpha: 1 }, tRep + 1.4);
tl.to($$(".status > div", chat2d), { autoAlpha: 1, x: 0, duration: 0.35, stagger: 0.35 }, tRep + 1.4);
tl.to(minis, { scale: 1, duration: 0.45, ease: "back.out(2.6)", stagger: 0.1 }, tRep + 2.2); minis.forEach((_, i) => cue("pop", tRep + 2.2 + i * 0.1, 0.3));

// 4. focus-pull list: the active card sharp, neighbours faded and blurred
const tList = Llist.start - 0.35;
tl.to(chat2d, { autoAlpha: 0, y: -160, filter: "blur(10px)", duration: 0.45, ease: "power2.in" }, tList - 0.3);
show(list, tList); tl.fromTo(list, { autoAlpha: 0 }, { autoAlpha: 1, duration: 0.3 }, tList);
const SLOT_Y = 440, GAP = 175, per = (Llist.end - Llist.start + 0.3) / N;
ITEMS.forEach((it, i) => gsap.set(it, { y: SLOT_Y + i * GAP, scale: i ? 0.9 : 1, autoAlpha: i ? 0.4 : 1, filter: i ? "blur(3px)" : "blur(0px)" }));
for (let k = 1; k < N; k++) {
  const t = Llist.start + k * per - 0.2; cue("swoosh", t, 0.25);
  ITEMS.forEach((it, i) => { const d = i - k; tl.to(it, { y: SLOT_Y + d * GAP, scale: d === 0 ? 1 : 0.9, autoAlpha: Math.abs(d) > 2 ? 0 : d === 0 ? 1 : 0.4, filter: d === 0 ? "blur(0px)" : "blur(3px)", duration: 0.45, ease: "power3.inOut" }, t); });
}
// 5. recap card
const tRecap = Llist.end + 0.35;
tl.to(list, { autoAlpha: 0, scale: 0.92, filter: "blur(8px)", duration: 0.35, ease: "power2.in" }, tRecap - 0.2);
show(recap, tRecap);
const rh = $$("h2, h3", recap), rm = $$(".helper", recap);
gsap.set(rh, { autoAlpha: 0, y: 30, filter: "blur(10px)" }); gsap.set(rm, { scale: 0 });
tl.to(rh, { autoAlpha: 1, y: 0, filter: "blur(0px)", duration: 0.45, stagger: 0.12 }, tRecap);
tl.to(rm, { scale: 1, duration: 0.45, ease: "back.out(2.4)", stagger: 0.07 }, tRecap + 0.2); rm.forEach((_, i) => cue("pop", tRecap + 0.2 + i * 0.07, 0.3));
// 6. the app window rises and the camera pushes in on the chat column
const tApp = Lcards[0].start - 0.75;
tl.to(recap, { autoAlpha: 0, y: -120, filter: "blur(10px)", duration: 0.5, ease: "power2.in" }, tApp - 0.15);
show(appWrap, tApp); cue("whoosh", tApp, 0.5);
tl.fromTo(app, { y: 700, rotateX: 18, filter: "blur(10px)" }, { y: 0, rotateX: 0, filter: "blur(0px)", duration: 0.8, ease: "power3.out" }, tApp);
tl.to(app, { scale: 1.6, x: -175, y: 40, duration: 0.9, ease: "power3.inOut" }, tApp + 0.55);

// 7. each helper posts its card; the previous card slides up and blurs away
SLIDES.forEach((s) => gsap.set(s, { autoAlpha: 0, y: 120 }));
S.cards.forEach((c, i) => {
  const s = SLIDES[i], t = Lcards[i].start - 0.35;
  tl.to(s, { autoAlpha: 1, y: 0, duration: 0.55 }, t); cue("swoosh", t, 0.4);
  if (i) tl.to(SLIDES[i - 1], { autoAlpha: 0, y: -160, filter: "blur(6px)", duration: 0.5, ease: "power2.in" }, t - 0.1);
  CARD[c.kind].animate(s, Lcards[i].start, c, HID[c.helper]);
});

// 8. finale: zoom out to a wall of windows, mascot burst, headline
const tOut = Lcards[Lcards.length - 1].end + 0.5;
CELLS.forEach(({ d, r, c }) => gsap.set(d, { left: CX - 150 + c * 330, top: CY - 126 + r * 285, autoAlpha: 0 }));
tl.to(app, { scale: 0.333, x: 0, y: 0, duration: 0.9, ease: "power3.inOut" }, tOut); cue("whoosh", tOut, 0.55);
show(grid, tOut + 0.3); tl.to(CELLS.map((x) => x.d), { autoAlpha: 1, duration: 0.4, stagger: 0.015 }, tOut + 0.3);
tl.to([appWrap, grid], { scale: 0.55, duration: 1.0, ease: "power2.in" }, tOut + 0.8);
const tBurst = tOut + 1.6;
tl.to([appWrap, grid], { autoAlpha: 0, filter: "blur(10px)", duration: 0.3 }, tBurst - 0.15);
show(burst, tBurst - 0.15); cue("burst", tBurst - 0.15, 0.8); cue("whoosh", tBurst - 0.1, 0.6);
const bp = { p: 0 };
gsap.set(core, { scale: 0 }); tl.to(core, { scale: 1, duration: 0.3, ease: "back.out(3)" }, tBurst - 0.15);
tl.to(bp, { p: 1, duration: 1.6, ease: "power2.out" }, tBurst);
tl.to(core, { scale: 0, duration: 0.35, ease: "back.in(2)" }, tBurst + 0.8);
tl.to(burst, { filter: "blur(16px)", autoAlpha: 0, duration: 0.45 }, tBurst + 0.95);
const tFin = Math.max(Lfin.start - 0.35, tBurst + 1.35);
show(finale, tFin);
const fh = $$("h2, .with", finale), fm = $$(".helper", finale);
gsap.set(fh, { autoAlpha: 0, y: 30, filter: "blur(12px)" }); gsap.set(fm, { scale: 0 });
tl.to(fh, { autoAlpha: 1, y: 0, filter: "blur(0px)", duration: 0.5, stagger: 0.2 }, tFin);
tl.to(fm, { scale: 1, duration: 0.45, ease: "back.out(2.4)", stagger: 0.08 }, tFin + 0.15); fm.forEach((_, i) => cue("pop", tFin + 0.15 + i * 0.08, 0.3));
// 9. end card
const tEnd = Math.max(Lend.start - 0.5, tFin + 1.2);
tl.to(finale, { autoAlpha: 0, scale: 0.9, filter: "blur(8px)", duration: 0.4, ease: "power2.in" }, tEnd - 0.3);
show(end, tEnd);
const eb = $(".lock .b", end), es = $(".lock span", end), ebtn = $(".btn", end), efine = $(".fine", end);
gsap.set(eb, { scale: 0 }); gsap.set([es, ebtn, efine], { autoAlpha: 0, y: 20 });
tl.to(eb, { scale: 1, duration: 0.45, ease: "back.out(3)" }, tEnd); cue("pop", tEnd, 0.5);
tl.to(es, { autoAlpha: 1, y: 0, duration: 0.45 }, tEnd + 0.2);
tl.to(ebtn, { autoAlpha: 1, y: 0, duration: 0.45, ease: "back.out(2)" }, tEnd + 0.5);
tl.to(efine, { autoAlpha: 1, y: 0, duration: 0.4 }, tEnd + 0.8);
tl.set({}, {}, TOTAL);

// ---------- per-frame procedural layer ----------
const caret = $(".caret", chat2d), capSpan = $("span", cap);
function frame(t) {
  world.style.transform = `translateZ(${cam.z}px)`;                       // tunnel dolly, depth blur, pass-the-camera fade
  for (const f of FLY) {
    const zc = f.z + cam.z;
    f.node.style.transform = `translate3d(${f.x}px, ${f.y}px, ${f.z}px) rotate(${f.rot}deg) translate(-50%,-50%)`;
    const near = zc > -500 ? Math.min(1, (zc + 500) / 500) : 0;
    f.node.style.filter = `blur(${(near * 14 + Math.max(0, (-zc - 2600) / 260)).toFixed(1)}px)`;
    f.node.style.opacity = zc > 300 ? 0 : 1;
  }
  caret.style.opacity = Math.floor(t * 2.2) % 2 ? 0 : 1;                  // caret blink
  const p = bp.p;                                                          // burst spiral
  for (const q of PARTS) {
    const ang = (q.arm * 36 + q.ring * 9 + p * 70) * Math.PI / 180, rad = (60 + q.ring * 52) * p;
    q.d.style.transform = `translate(${CX + Math.cos(ang) * rad}px, ${CY + Math.sin(ang) * rad}px) scale(${0.25 + q.ring * 0.11 * p}) rotate(${ang * 40}deg)`;
    q.d.style.opacity = p > 0.02 ? 1 : 0;
  }
  const c = S.captions && timing.lines.find((l) => l.text && t >= l.start - 0.05 && t <= l.end + 0.25);   // captions
  capSpan.textContent = c ? c.text : ""; cap.style.opacity = c ? 1 : 0;
}

window.__MOTION__ = {
  duration: TOTAL, width: W, height: H,
  ready: document.fonts.ready,
  timingPath: typeof __TIMING_PATH__ === "string" ? __TIMING_PATH__ : "unknown",
  cues: CUES.sort((a, b) => a.at - b.at),
  seek(t) { tl.seek(t, false); frame(t); },
};
window.__MOTION__.seek(0);
