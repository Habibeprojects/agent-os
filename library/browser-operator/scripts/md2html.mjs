#!/usr/bin/env node
// Markdown -> editor-safe HTML for rich-text paste. Zero dependencies.
//   node scripts/md2html.mjs article.md            -> HTML on stdout
//   node scripts/md2html.mjs article.md --stats    -> counts to compare with __k.richStats() after pasting
//   node scripts/md2html.mjs article.md --js       -> a JSON string literal, ready to put inside javascript_tool
// Handles: # headings, paragraphs, - / * / 1. lists (one level), > quotes, ---, **bold**, *italic*,
// `code`, [text](url), ![alt](url). Anything fancier: check the result before pasting.
import { readFileSync, existsSync } from "node:fs";

const [file, ...flags] = process.argv.slice(2);
if (!file || !existsSync(file)) {
  console.error(`md2html: give a Markdown file that exists (got "${file ?? ""}"). Usage: node scripts/md2html.mjs article.md [--stats|--js]`);
  process.exit(1);
}
const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const inline = (s) => esc(s)
  .replace(/`([^`]+)`/g, "<code>$1</code>")
  .replace(/!\[([^\]]*)\]\(([^)\s]+)\)/g, '<img alt="$1" src="$2">')
  .replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, '<a href="$2">$1</a>')
  .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
  .replace(/(^|[^*])\*([^*\s][^*]*)\*/g, "$1<em>$2</em>");

const lines = readFileSync(file, "utf8").replace(/\r\n/g, "\n").split("\n");
const out = []; let para = []; let list = null;
const flushPara = () => { if (para.length) { out.push(`<p>${inline(para.join(" "))}</p>`); para = []; } };
const flushList = () => { if (list) { out.push(`<${list.tag}>${list.items.map((i) => `<li><p>${inline(i)}</p></li>`).join("")}</${list.tag}>`); list = null; } };

for (const raw of lines) {
  const line = raw.trimEnd();
  let m;
  if (!line.trim()) { flushPara(); flushList(); continue; }
  if ((m = line.match(/^(#{1,6})\s+(.*)$/))) { flushPara(); flushList(); out.push(`<h${m[1].length}>${inline(m[2])}</h${m[1].length}>`); continue; }
  if (/^(-{3,}|\*{3,})$/.test(line.trim())) { flushPara(); flushList(); out.push("<hr>"); continue; }
  if ((m = line.match(/^>\s?(.*)$/))) { flushPara(); flushList(); out.push(`<blockquote><p>${inline(m[1])}</p></blockquote>`); continue; }
  if ((m = line.match(/^\s*([-*+]|\d+[.)])\s+(.*)$/))) {
    flushPara();
    const tag = /\d/.test(m[1]) ? "ol" : "ul";
    if (!list || list.tag !== tag) { flushList(); list = { tag, items: [] }; }
    list.items.push(m[2]); continue;
  }
  if (list && /^\s{2,}\S/.test(raw)) { list.items[list.items.length - 1] += " " + line.trim(); continue; }
  flushList(); para.push(line.trim());
}
flushPara(); flushList();
const html = out.join("");

if (flags.includes("--stats")) {
  const count = (re) => (html.match(re) || []).length;
  console.log(JSON.stringify({
    h1: count(/<h1>/g), h2: count(/<h2>/g), h3: count(/<h3>/g), li: count(/<li>/g),
    strong: count(/<strong>/g), links: [...html.matchAll(/<a href="([^"]+)"/g)].map((x) => x[1]), imgs: count(/<img /g),
  }));
} else if (flags.includes("--js")) {
  console.log(JSON.stringify(html));
} else {
  console.log(html);
}
