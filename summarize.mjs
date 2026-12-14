#!/usr/bin/env node
import { Agent } from "@cursor/sdk";
import fs from "node:fs";
import path from "node:path";

const KEYS = [
  "scientific_question",
  "data_source",
  "sample_size",
  "approach",
  "findings",
  "conclusion",
  "limitations",
];
const MAX = 200;

function extractJson(text) {
  if (!text) return null;
  const fence = text.match(/```(?:json)?\s*([\s\S]*?)```/);
  const raw = fence ? fence[1] : text;
  const start = raw.indexOf("{");
  const end = raw.lastIndexOf("}");
  if (start < 0 || end <= start) return null;
  try {
    return JSON.parse(raw.slice(start, end + 1));
  } catch {
    return null;
  }
}

function clip(s, n = MAX) {
  s = String(s || "").trim();
  const chars = [...s];
  if (chars.length <= n) return s;
  return chars.slice(0, n - 1).join("") + "...";
}

function stripBulletPrefix(x) {
  let s = String(x || "").trim();
  // Only strip real list markers ("- ", "* ", "1. ", "1) "), never leading digits of numbers like 873,716.
  const re = /^([-*+]|\d+[.)])\s+/;
  while (re.test(s)) {
    s = s.replace(re, "").trim();
  }
  return s;
}

function splitPoints(s) {
  let parts = String(s)
    .split(/\r?\n/)
    .map(stripBulletPrefix)
    .filter(Boolean);
  if (parts.length > 1) return parts;
  const one = parts[0] || stripBulletPrefix(s);
  if (!/[;\uFF1B]/.test(one)) {
    return one ? [one] : [];
  }
  const seps = new Set([";", "\uFF1B"]);
  parts = [];
  let buf = "";
  for (const ch of one) {
    if (seps.has(ch)) {
      const t = stripBulletPrefix(buf);
      if (t) parts.push(t);
      buf = "";
    } else {
      buf += ch;
    }
  }
  const last = stripBulletPrefix(buf);
  if (last) parts.push(last);
  return parts.length ? parts : one ? [one] : [];
}

function toBullets(s, n = MAX) {
  s = clip(s, n);
  if (!s) return "- \u6458\u8981\u672a\u63d0\u4f9b";
  const parts = splitPoints(s);
  const out = [];
  let used = 0;
  for (const p of parts) {
    const piece = clip(p, Math.max(20, n - used));
    if (!piece) continue;
    out.push(`- ${piece}`);
    used += [...piece].length;
    if (used >= n) break;
  }
  return (out.length ? out : [`- ${clip(s)}`]).join("\n");
}

function emptyZh(reason) {
  const o = { why: toBullets(reason || "\u751f\u6210\u5931\u8d25") };
  for (const k of KEYS) o[k] = toBullets("\u5f85\u751f\u6210");
  return o;
}

async function summarizeOne(paper, field, model, apiKey, cwd) {
  const authors = (paper.authors || []).slice(0, 5).join(", ");
  const prompt = [
    "\u4f60\u662f\u79d1\u7814\u52a9\u624b\u3002\u53ea\u6839\u636e\u6807\u9898/\u6458\u8981/\u5143\u6570\u636e\u8f93\u51fa\u4e25\u683c JSON\uff08\u65e0 Markdown\u3001\u65e0\u5de5\u5177\u8c03\u7528\u3001\u65e0\u89e3\u91ca\uff09\u3002",
    `\u7814\u7a76\u4e3b\u9898\uff1a${field}`,
    "\u5b57\u6bb5\uff1awhy, scientific_question, data_source, sample_size, approach, findings, conclusion, limitations",
    "\u683c\u5f0f\uff1a",
    "1) \u6bcf\u5b57\u6bb5\u603b\u5b57\u6570<=200",
    "2) \u591a\u4fe1\u606f\u7528\u5206\u70b9\u884c\uff0c\u6bcf\u884c\u4ee5 '- ' \u5f00\u5934",
    "3) why=\u4e0e\u4e3b\u9898\u5173\u8054\uff1b\u5176\u4f59\u4e3a\u4e03\u6bb5\u89e3\u8bfb",
    "4) \u7f3a\u5931\u4fe1\u606f\u5199\u300c\u6458\u8981\u672a\u63d0\u4f9b\u300d\uff0c\u7981\u7f16\u9020\u6570\u5b57",
    "5) \u5168\u4e2d\u6587\u3001\u7b80\u77ed",
    "",
    `\u6807\u9898\uff1a${paper.title || ""}`,
    `\u671f\u520a\uff1a${paper.journal || ""}`,
    `\u65e5\u671f\uff1a${paper.pub_date || ""}`,
    `DOI: ${paper.doi || ""}`,
    `\u4f5c\u8005\uff1a${authors}`,
    `\u6458\u8981\uff1a${paper.abstract || "(none)"}`,
  ].join("\n");

  const result = await Agent.prompt(prompt, {
    apiKey,
    model: { id: model },
    local: { cwd },
  });
  if (result.status !== "finished") {
    return emptyZh(result.error?.message || `status=${result.status}`);
  }
  const parsed = extractJson(result.result || "");
  if (!parsed) return emptyZh("\u6a21\u578b\u672a\u8fd4\u56de\u53ef\u89e3\u6790 JSON");
  const out = { why: toBullets(parsed.why) };
  for (const k of KEYS) out[k] = toBullets(parsed[k] || "\u6458\u8981\u672a\u63d0\u4f9b");
  return out;
}

async function main() {
  const inPath = process.argv[2];
  const outPath = process.argv[3];
  if (!inPath || !outPath) {
    console.error("Usage: node summarize.mjs <input.json> <output.json>");
    process.exit(2);
  }
  const apiKey = process.env.CURSOR_API_KEY;
  if (!apiKey) {
    console.error("Missing CURSOR_API_KEY");
    process.exit(1);
  }
  const input = JSON.parse(fs.readFileSync(inPath, "utf8"));
  const model = input.model || "composer-2.5";
  const field = input.field || "research topic";
  const cwd = input.cwd || process.cwd();
  const papers = input.papers || [];
  const zh_list = [];
  for (let i = 0; i < papers.length; i++) {
    const p = papers[i];
    process.stderr.write(`[ai] ${i + 1}/${papers.length} ${((p.title || "").slice(0, 60))}\n`);
    try {
      zh_list.push(await summarizeOne(p, field, model, apiKey, cwd));
    } catch (e) {
      zh_list.push(emptyZh(String(e?.message || e)));
    }
  }
  fs.mkdirSync(path.dirname(outPath), { recursive: true });
  fs.writeFileSync(outPath, JSON.stringify({ zh_list }, null, 2), "utf8");
  process.stderr.write(`[ai] wrote ${outPath}\n`);
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
