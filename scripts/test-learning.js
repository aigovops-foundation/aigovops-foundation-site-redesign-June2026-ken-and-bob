#!/usr/bin/env node
/*
 * Learning pages — the Rotary checker's rule set and the contracts the Community AI Guide PRD
 * (v0.1, Appendix A) puts on it, plus page-level checks on all three learning pages.
 *
 *   node scripts/test-learning.js
 *
 * The checker's rules live in learning/ai-for-rotarians/index.html between `rules:start` and
 * `rules:end` as plain data and pure functions. This test loads exactly that block in a Node vm,
 * so it exercises the code the page runs, not a copy of it.
 */
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ROOT = path.join(__dirname, "..");
const read = (p) => fs.readFileSync(path.join(ROOT, p), "utf8");
let pass = 0, fail = 0;
function ok(cond, msg) {
  if (cond) { pass++; console.log("  ✅  " + msg); }
  else { fail++; console.log("  ❌  " + msg); }
}
function section(t) { console.log("\n" + t); }

const ROTARY = "learning/ai-for-rotarians/index.html";
const GUIDE = "learning/ai-guide/index.html";
const POLICY = "learning/ai-policy-10-questions/index.html";
const page = read(ROTARY);

// ── load the rule set ───────────────────────────────────────────────────────────────────────────
const m = page.match(/\/\* rules:start[\s\S]*?\*\/([\s\S]*?)\/\* rules:end \*\//);
if (!m) { console.log("  ❌  rules:start / rules:end block not found in " + ROTARY); process.exit(1); }
const ctx = {};
vm.createContext(ctx);
vm.runInContext(m[1] + "\nthis.API = { RULESET, TASKS, INPUT_GROUPS, TOOLS, WEB, MEET_KIND, MEET_SENS, MEET_AGREE, BOT_NAME, PERM_ASK, PERSONAL, HARD, V, evaluate, record, blankState };", ctx);
const { RULESET, TASKS, INPUT_GROUPS, TOOLS, WEB, MEET_KIND, MEET_SENS, MEET_AGREE, BOT_NAME, PERM_ASK, PERSONAL, HARD, V, evaluate, record, blankState } = ctx.API;

function st(over) {
  const s = blankState();
  Object.keys(over || {}).forEach((k) => { s[k] = over[k]; });
  if (over && over.meet) s.meet = Object.assign({ kind: null, sens: null, agree: null }, over.meet);
  return s;
}
const words = (r) => r.R.map((x) => x.t).join(" ");

// ── Appendix A.2 — the ten acceptance tests ───────────────────────────────────────────────────
section("[1] PRD Appendix A.2 acceptance tests");
{
  const r = evaluate(blankState());
  ok(r.level === "none" && r.word === "Answer the questions", "A1 no task or input selected → no green; asks for the missing answers");
  ok(r.missing.length >= 3, "A1 the missing answers are listed (" + r.missing.length + ")");
}
{
  const r = evaluate(st({ task: "social", inputs: ["public"], tool: "unsure" }));
  ok(r.level === "proceed" && r.word === "Proceed with these checks", "A2 invitation from club-written public details → Proceed with these checks");
  ok(r.todos.some((t) => t.sec === "§9") && r.todos.some((t) => t.sec === "§10"), "A2 … with the accuracy and disclosure checks");
}
{
  const r = evaluate(st({ task: "design", inputs: ["photos"], perm: { photos: "no" }, tool: "licensed" }));
  ok(r.level === "dont" && /online isn't permission/.test(words(r)), "A3 publicly visible photo, no permission → paused: online isn't permission");
  const w = evaluate(st({ task: "design", inputs: ["web"], web: "unknown", tool: "licensed" }));
  ok(w.level === "change" && /online doesn't make it free/.test(words(w)), "A3 a website image with no permission is not treated as permitted");
}
{
  const r = evaluate(st({ task: "social", inputs: ["donors"], tool: "licensed" }));
  ok(r.level === "dont" && /whatever the tool's settings/.test(words(r)), "A4 donor spreadsheet + licensed no-training tool → the tool is not permission");
}
{
  const r = evaluate(st({ task: "design", inputs: ["public", "addlogo"], tool: "unsure" }));
  ok(r.level === "proceed", "A5 unbranded flyer, official logo added afterward → not blocked");
  ok(r.todos.some((t) => /Brand Center/.test(t.t)), "A5 … and the separate brand workflow is explained");
}
{
  ok(evaluate(st({ task: "design", inputs: ["logos"], tool: "licensed" })).level === "dont", "A6 a logo uploaded into the AI tool → logo restriction applies");
  ok(evaluate(st({ task: "brandgfx", inputs: ["public"], tool: "licensed" })).level === "dont", "A6 making or changing a logo with AI → logo restriction applies");
}
{
  const r = evaluate(st({ task: "notes", meet: { kind: "live", sens: "yes", agree: "yes" }, tool: "licensed" }));
  ok(r.level === "dont" && /agreeing doesn't change/.test(words(r)), "A7 AI transcription of a sensitive meeting with agreement → consent doesn't lift the restriction");
}
{
  const r = evaluate(st({ task: "notes", meet: { kind: "live", sens: "no", agree: "objected" }, tool: "licensed" }));
  ok(r.level === "dont" && /objection/.test(words(r)), "A8 public meeting where someone objects → respect the objection");
}
{
  const r = evaluate(st({ task: "social", inputs: ["public", "money"], tool: "licensed" }));
  ok(r.level === "dont" && r.R[0].l === "dont", "A9 benign task + restricted data → the restricted-data rule wins");
  ok(/placeholder/.test(r.next.t), "A9 … and the next step says how to revise");
}
{
  const s = st({ task: "social", inputs: ["public"], tool: "licensed" });
  const before = evaluate(s).level;
  s.inputs.push("donors");
  const after = evaluate(s).level;
  ok(before === "proceed" && after === "dont", "A10 changing to a more restrictive input recalculates: proceed → dont");
  ok(/\.addEventListener\("click"[\s\S]{0,1600}update\(\)/.test(page.slice(page.indexOf("/* ---------- Checker UI"))), "A10 every chip tap re-runs the verdict (update() on click)");
}

// ── Appendix A.1 fixes and section 6.1 rules ──────────────────────────────────────────────────
section("[2] Verdict vocabulary and the limitation line (A.1 critical)");
ok(!/Good to go/i.test(page), "the page never says “Good to go”");
ok(V.proceed[0] === "Proceed with these checks" && V.change[0] === "Change this, then proceed" && V.ask[0] === "Ask this person" && V.dont[0] === "Don't use this workflow",
  "the four verdicts use the PRD's words exactly");
ok(/<p class="rr-vlimit"[^>]*>Based on your selections; not Rotary approval\.<\/p>/.test(page), "“Based on your selections; not Rotary approval.” sits beside the verdict");
ok(/var state = blankState\(\);/.test(page), "the checker starts with nothing picked");

section("[3] No green while answers are missing; restrictive rules always win (6.1)");
{
  // A seeded walk over thousands of states: whatever the mix, a missing answer is never green,
  // a hard-stop input is never outranked, and every non-OK reason carries a way forward and a section.
  let seed = 20261101;
  const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
  const pick = (a) => a[Math.floor(rnd() * a.length)];
  const inputIds = [].concat(...INPUT_GROUPS.map((g) => g[1].map((x) => x[0])));
  let greenWithMissing = 0, hardBeaten = 0, noFix = 0, noSec = 0, n = 0;
  for (let i = 0; i < 6000; i++) {
    const s = blankState();
    if (rnd() < 0.9) s.task = pick(TASKS)[0];
    const k = Math.floor(rnd() * 4);
    for (let j = 0; j < k; j++) { const id = pick(inputIds); if (s.inputs.indexOf(id) === -1) s.inputs.push(id); }
    PERSONAL.forEach((p) => { if (s.inputs.indexOf(p) !== -1 && rnd() < 0.8) s.perm[p] = pick(PERM_ASK[p][1])[0]; });
    if (rnd() < 0.8) s.web = pick(WEB)[0];
    if (rnd() < 0.8) s.meet.kind = pick(MEET_KIND)[0];
    if (rnd() < 0.8) s.meet.sens = pick(MEET_SENS)[0];
    if (rnd() < 0.8) s.meet.agree = pick(MEET_AGREE)[0];
    if (rnd() < 0.8) s.bot = pick(BOT_NAME)[0];
    if (rnd() < 0.85) s.tool = pick(TOOLS)[0];
    const r = evaluate(s); n++;
    if (r.missing.length && (r.level === "proceed" || r.level === "change" || r.level === "ask")) greenWithMissing++;
    if (Object.keys(HARD).some((h) => s.inputs.indexOf(h) !== -1) && r.level !== "dont") hardBeaten++;
    r.R.forEach((x) => { if (x.l !== "ok" && !x.fix) noFix++; if (!x.sec) noSec++; });
  }
  ok(greenWithMissing === 0, "no verdict other than “Answer” or “Don't” while an answer is missing (" + n + " states)");
  ok(hardBeaten === 0, "a confidential or logo input always ends in “Don't”, whatever else is chosen");
  ok(noFix === 0, "every Don't, Change and Ask carries a way forward");
  ok(noSec === 0, "every reason cites a guideline section");
}
Object.keys(HARD).forEach((h) => {
  const r = evaluate(st({ task: "newsletter", inputs: [h], tool: "licensed" }));
  ok(r.level === "dont", "a licensed no-training tool doesn't override: " + h);
});

section("[4] Consent follow-ups, minors, logos, meetings (A.1 high)");
ok(evaluate(st({ task: "social", inputs: ["minors"], perm: { minors: "verbal" }, tool: "licensed" })).level === "change", "minors with spoken approval only → change (get it in writing)");
ok(evaluate(st({ task: "social", inputs: ["minors"], perm: { minors: "written" }, tool: "licensed" })).level === "proceed", "minors with written guardian approval, licensed tool → proceed");
ok(evaluate(st({ task: "social", inputs: ["minors"], perm: { minors: "no" }, tool: "licensed" })).level === "dont", "minors without approval → don't");
ok(evaluate(st({ task: "newsletter", inputs: ["youth"], tool: "unsure" })).level === "proceed", "a general mention of youth programs is not treated as a child's image");
ok(evaluate(st({ task: "social", inputs: ["minors"], tool: "licensed" })).level === "none", "minors with the permission question unanswered → no verdict yet");
ok(evaluate(st({ task: "social", inputs: ["contacts"], perm: { contacts: "yes" }, tool: "free" })).level === "change", "permission plus a free tool → change to a licensed tool");
ok(evaluate(st({ task: "notes", meet: { kind: "live", sens: "no", agree: "notasked" }, tool: "licensed" })).level === "change", "live note-taking nobody was asked about → change: ask first");
ok(evaluate(st({ task: "notes", meet: { kind: "live", sens: "no", agree: "yes" }, tool: "licensed" })).level === "proceed", "routine meeting, everyone agreed → proceed");
ok(evaluate(st({ task: "notes", meet: { kind: "existing", sens: "yes" }, inputs: ["contacts"], perm: { contacts: "yes" }, tool: "licensed" })).level === "change", "existing notes of a sensitive meeting → take the private parts out");
ok(evaluate(st({ task: "notes", meet: { kind: "live", sens: "unsure" }, tool: "licensed" })).level === "ask", "sensitivity unknown → ask the chair");
ok(evaluate(st({ task: "notes", meet: { kind: "live", sens: "no" }, tool: "licensed" })).level === "none", "live notes with the agreement question unanswered → no verdict yet");
ok(evaluate(st({ task: "design", inputs: ["web"], web: "rotary", tool: "licensed" })).level === "dont", "Rotary International's own web content → needs its permission");
ok(evaluate(st({ task: "notes", meet: { kind: "existing", sens: "no" }, tool: "licensed" })).level === "none", "existing notes still have to say what goes in (Devin #202)");
ok(evaluate(st({ task: "notes", meet: { kind: "existing", sens: "no" }, inputs: ["public"], tool: "licensed" })).level === "proceed", "existing routine notes with their input answered → proceed");
ok(evaluate(st({ task: "bot", inputs: ["public"], tool: "licensed" })).level === "none", "a chatbot's name question unanswered → no verdict yet (Devin #202)");
ok(evaluate(st({ task: "bot", inputs: ["public"], bot: "unclear", tool: "licensed" })).level === "change", "a chatbot named like \u201cRotary Helper\u201d → change, matching the quiz");
ok(evaluate(st({ task: "bot", inputs: ["public"], bot: "clear", tool: "licensed" })).level === "proceed", "a chatbot named for the club, operator stated → proceed");
{
  const skill = read("skills/rotary-ai-guidelines/SKILL.md");
  ok(["Proceed with these checks", "Change this, then proceed", "Ask this person", "Don't use this workflow"].every((w) => skill.indexOf(w) !== -1) && !/Check first|\bGo\b\./.test(skill),
    "the Rotary skill uses the checker's four verdicts, not the old Go / Check first ladder (Devin #202)");
  ok(/someone objected → \*\*Don't\*\*/i.test(skill) && /spoken only → \*\*Change\*\*/.test(skill), "the skill's meeting and consent branches match the checker");
}
ok(evaluate(st({ task: "design", inputs: ["web"], web: "own", tool: "licensed" })).level === "proceed", "the club's own web material → fine");

section("[5] “Something else” and “Not sure” pause with a next action (6.1)");
{
  const a = evaluate(st({ task: "other", inputs: ["public"], tool: "licensed" }));
  ok(a.level === "ask" && /Support Center/.test(a.next.t), "Something else → Ask this person, naming who");
  const b = evaluate(st({ task: "social", inputs: ["unsure"], tool: "licensed" }));
  ok(b.level === "ask" && /If in doubt, don't upload it/.test(words(b)), "Not sure what's in it → Ask, quoting “If in doubt, don't upload it”");
  ok(TOOLS.some((t) => t[0] === "unsure") && TASKS.some((t) => t[0] === "other"), "tasks offer “Something else” and tools offer “Not sure”");
}

section("[6] One next step resolves the task (A.1 medium)");
{
  const d = evaluate(st({ task: "social", inputs: ["donors"], tool: "licensed" }));
  ok(/template with placeholders/.test(d.next.t), "donor data → the next step removes it and offers the template route");
  const l = evaluate(st({ task: "design", inputs: ["logos"], tool: "licensed" }));
  ok(/add your official logo by hand/.test(l.next.t), "logo upload → the next step is the separate logo workflow");
  ok(!/Thursday/.test(d.next.t + l.next.t), "a verdict's next step is never the Thursday session");
  ok(/<span class="rr-label">Want help\?<\/span>/.test(page) && /id="rr-local"/.test(page), "the Thursday session sits under “Want help?” with the viewer's local time");
}

section("[7] Self-check record (6.5)");
{
  const s = st({ task: "social", inputs: ["public", "contacts"], perm: { contacts: "yes" }, tool: "licensed" });
  const rec = record(s, evaluate(s), "2026-11-01");
  ok(/not certification, and not Rotary approval/i.test(rec), "the record says it is a self-check, not certification or Rotary approval");
  ok(rec.indexOf(RULESET.id) !== -1 && rec.indexOf("v" + RULESET.version) !== -1, "the record carries the rule-set id and version");
  ok(!/undefined|null/.test(rec), "the record has no blanks from missing labels");
  ok(/Verdict: Proceed with these checks/.test(rec) && /Permission, the names and contacts: Yes/.test(rec), "the record lists the verdict and each permission answer");
  ok(/id="rr-record-btn"/.test(page), "the verdict offers “Copy a record of this check”");
}

section("[8] Edition, naming and privacy-safe counting (6.6, decisions 1 and 8)");
ok(/Rule set v0\.2/.test(page) && /reviewed 1 November 2026/.test(page), "the page shows the rule-set version and review date");
ok(/<h1 class="rr-h1">AI guide for Rotary members<\/h1>/.test(page) && /<title>AI Guide for Rotary Members \| AiGovOps Foundation<\/title>/.test(page), "the instance is named “AI guide for Rotary members”");
ok(!/AI for Rotarians/.test(page), "the old app name is gone from the page");
ok(/plausible\("Rotary check", \{ props:/.test(page), "a check is counted with a named event");
{
  const chunk = page.slice(page.indexOf("function countCheck"), page.indexOf("function countCheck") + 700);
  ok(chunk.length > 50 && /verdict:/.test(chunk) && /task:/.test(chunk) && !/perm|record\(/.test(chunk), "the count carries the verdict and task categories only, never answers about people or a record");
}

// ── all learning pages ─────────────────────────────────────────────────────────────────────────
section("[9] All learning pages");
[ROTARY, GUIDE, POLICY].forEach((p) => {
  const html = read(p);
  const scripts = [...html.matchAll(/<script(?![^>]*\bsrc=)(?![^>]*type="application\/json")[^>]*>([\s\S]*?)<\/script>/g)].map((x) => x[1]);
  let bad = "";
  scripts.forEach((code, i) => { try { new vm.Script(code); } catch (e) { bad = "script " + i + ": " + e.message; } });
  ok(!bad, p + ": every inline script parses" + (bad ? " (" + bad + ")" : ""));
  ok(/Created using AI tools/.test(html), p + ": carries the “Created using AI tools” disclosure");
  ok(/buy\.stripe\.com\/bJedR8adY8xe12lgo15J606/.test(html), p + ": offers the Foundation's donation link, after the value");
  ok(!/zeffy/i.test(html), p + ": one donation platform (no Zeffy)");
});
{
  const g = read(GUIDE);
  ok(/General guidance, not your organization's approval/.test(g), "Wren is labelled general guidance, not your organization's approval");
  ok(/"\/recording\/delete"/.test(g) && /delete_token/.test(g), "a visitor can delete their voice memo straight away");
  ok(/media-src 'self' blob:/.test(g), "the guide's CSP allows playback of a recording before it is sent");
}
{
  const priv = read("privacy.html");
  ok(/Wren/.test(priv) && /Anthropic/.test(priv) && /14 days/.test(priv) && /ElevenLabs/.test(priv), "the privacy page covers Wren chat, voice memos and their processors");
}
ok(fs.existsSync(path.join(ROOT, "docs/community-ai-guide/DECISIONS.md")), "the twelve agreed decisions are recorded in docs/community-ai-guide/DECISIONS.md");

section("[10] Printable QR cards: the Rotary card and the any-group card");
{
  const builder = read("scripts/build_qr_card.py");
  ok(/If in doubt, don't upload it/.test(builder), "the backs close on the guidelines' own rule of thumb");
  ok(/SITE = "https:\/\/www\.aigovops-foundation\.com"/.test(builder) && /utm_source=qr-card/.test(builder), "each card points at the canonical site, tagged so scans can be counted");
  ok(/scrollHeight > el\.clientHeight/.test(builder) && /raise SystemExit/.test(builder), "the build fails rather than clip or spill a card whose text no longer fits");
  for (const [slug, pagePath, label] of [["ai-for-rotarians", ROTARY, "the Rotary guide"], ["ai-guide", GUIDE, "Wren's guide"]]) {
    const pdf = path.join(ROOT, "learning", slug, "qr-card.pdf"), svg = path.join(ROOT, "learning", slug, "qr.svg");
    ok(fs.existsSync(pdf) && fs.statSync(pdf).size > 20000 && fs.readFileSync(pdf).slice(0, 5).toString() === "%PDF-", slug + ": the printable card PDF is there");
    ok(fs.existsSync(svg) && /<svg[\s\S]*<path/.test(fs.readFileSync(svg, "utf8")), slug + ": the QR code is there as a vector SVG");
    const pages = (fs.readFileSync(pdf, "latin1").match(/\/Type\s*\/Page[^s]/g) || []).length;
    ok(pages === 2, slug + ": exactly two pages, fronts then do's-and-don'ts backs (got " + pages + ")");
    ok(new RegExp('"slug": "' + slug + '"').test(builder), slug + ": the builder renders this card");
    const html = read(pagePath);
    ok(html.includes("learning/" + slug + "/qr-card.pdf") && html.includes("learning/" + slug + "/qr.svg"), label + " links its card and its code");
  }
  // The any-group card is general guidance: it must not borrow Rotary's name or claim to be its rules.
  const anyGroup = builder.slice(builder.indexOf('"slug": "ai-guide"'));
  ok(!/Rotary/.test(anyGroup.slice(0, anyGroup.indexOf("},\n]"))), "the any-group card never mentions Rotary");
  ok(/no expert has checked/.test(anyGroup), "the any-group card carries the first test interview's worry: unchecked AI advice");
}

console.log("\nLEARNING: " + pass + " passed, " + fail + " failed");
process.exit(fail ? 1 : 0);
