// Chinese + English mode ("中文 English", e.g. "首页 Home").
// The app's own text is written inline as Indonesian/English pairs in many
// files. In this mode the app runs in English and this overlay adds the Chinese
// in front of every English text it knows, on the page as it is drawn.
// ponytail: DOM text overlay instead of a third language in every component;
// a text the dictionary lacks stays English. Upgrade path: move strings into
// translations.js per key if Chinese becomes a full language of its own.
import { ZH } from "./zhDictionary.js";

const CJK = /[㐀-鿿＀-￯]/;
const SKIP = new Set(["SCRIPT", "STYLE", "TEXTAREA", "INPUT", "CODE", "NOSCRIPT"]);
const ATTRS = ["placeholder", "title", "aria-label"];

// Keys with {1}, {2} ... ("{1} min ago") become patterns: {n} matches any text,
// {#n} only a number ("{#1} Dec"). Keys whose fixed part has no letters would
// match almost anything: left out.
const SLOT = /\{(#?)(\d)\}/g;
const RULES = Object.entries(ZH)
  .filter(([en]) => /\{#?\d\}/.test(en) && /[A-Za-z]{2}/.test(en.replace(SLOT, "")))
  .map(([en, zh]) => {
    const slots = [...en.matchAll(SLOT)];
    const fixed = en.split(/\{#?\d\}/).map((s) => s.replace(/[.*+?^$()|[\]\\{}]/g, "\\$&"));
    const body = fixed.reduce((acc, s, i) => acc + s + (i < slots.length ? (slots[i][1] ? "([\\d.,:%]+)" : "((?:(?![.!?。]\\s).)*?)") : ""), "");
    return { re: new RegExp(`^${body}$`), order: slots.map((m) => m[2]), zh, fixed: en.replace(SLOT, "").length };
  })
  .sort((a, b) => b.fixed - a.fixed);  // most specific pattern first

// Every word with letters starts with a capital or a digit: a name, a date, a code.
const nameLike = (text) => text.split(/\s+/).filter((w) => /[A-Za-z]/.test(w)).every((w) => /^[^A-Za-z]*[A-Z0-9]/.test(w));

function zhOf(core, depth = 0) {
  if (ZH[core] !== undefined) return ZH[core];
  if (depth > 4) return null;
  for (const r of RULES) {
    const m = core.match(r.re);
    if (!m) continue;
    const parts = Object.fromEntries(r.order.map((n, i) => [n, m[i + 1]]));
    // A changing part that is itself known text ("High") is shown in Chinese too.
    // One it cannot translate may stay English only when it is a name or a number
    // ("Rumah Pompa Atma Jaya", "13 Dec 2026"); plain English words there would
    // give half-translated text, so the rule does not apply.
    let ok = true;
    const zh = r.zh.replace(/\{(\d)\}/g, (_, n) => {
      const part = (parts[n] ?? "").trim();
      if (!part) return "";
      const t = zhOf(part, depth + 1);
      if (t) return t;
      if (!nameLike(part)) ok = false;
      return part;
    });
    if (ok) return zh;
  }
  // A text built from several known sentences: translate each one.
  const sentences = core.split(/(?<=[.!?])\s+/);
  if (sentences.length > 1) {
    const zh = sentences.map((s) => zhOf(s, depth + 1));
    if (zh.every(Boolean)) return zh.join("");
  }
  // A list joined with commas ("3 reached High, 1 went no higher than Medium").
  const items = core.split(/,\s+/);
  if (items.length > 1) {
    const zh = items.map((s) => (/[A-Za-z]/.test(s) ? zhOf(s, depth + 1) : s));
    if (zh.every(Boolean)) return zh.join("，");
  }
  return null;
}

// Returns "中文 English" for an English text the dictionary knows, else null.
export function toBilingual(text) {
  if (!text || CJK.test(text)) return null;
  const core = text.trim();
  if (!core || !/[A-Za-z]/.test(core)) return null;
  const zh = zhOf(core);
  if (!zh) return null;
  const at = text.indexOf(core);
  return `${text.slice(0, at)}${zh} ${core}${text.slice(at + core.length)}`;
}

function skipped(el) {
  for (let e = el; e; e = e.parentElement) {
    if (SKIP.has(e.tagName) || e.hasAttribute?.("data-no-zh")) return true;
  }
  return false;
}

const missing = new Set();

function doText(node) {
  if (!node.parentElement || skipped(node.parentElement)) return;
  const out = toBilingual(node.nodeValue);
  if (out) node.nodeValue = out;
  else if (node.nodeValue.trim() && /[A-Za-z]{2}/.test(node.nodeValue) && !CJK.test(node.nodeValue)) missing.add(node.nodeValue.trim());
}

function doAttrs(el) {
  if (skipped(el.parentElement) || el.hasAttribute("data-no-zh")) return;  // an input's placeholder is fine
  for (const a of ATTRS) {
    const v = el.getAttribute(a);
    if (!v) continue;
    const out = toBilingual(v);
    if (out) el.setAttribute(a, out);
  }
}

function walk(root) {
  if (root.nodeType === Node.TEXT_NODE) return doText(root);
  if (root.nodeType !== Node.ELEMENT_NODE) return;
  doAttrs(root);
  const tw = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT);
  for (let n = tw.nextNode(); n; n = tw.nextNode()) {
    if (n.nodeType === Node.TEXT_NODE) doText(n);
    else doAttrs(n);
  }
}

// Starts the overlay on document.body; returns a stop function.
export function startZhOverlay() {
  walk(document.body);
  const obs = new MutationObserver((records) => {
    for (const r of records) {
      if (r.type === "characterData") doText(r.target);
      else if (r.type === "attributes") doAttrs(r.target);
      else r.addedNodes.forEach(walk);
    }
  });
  obs.observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ATTRS });
  if (import.meta.env?.DEV) window.__zhMissing = missing;  // texts still without Chinese
  return () => obs.disconnect();
}
