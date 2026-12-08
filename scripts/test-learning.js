#!/usr/bin/env node
/*
 * Learning pages — the Rotary checker's rule set and the contracts the Community AI Guide PRD
 * (v0.1, Appendix A) puts on it, plus page-level checks on all three learning pages.
 *
 *   node scripts/test-learning.js
 *
 * The Rotary checker uses the pinned Community AI Guide engine. This test runs the vendored
 * classic-script artifact and proves the page adapter aliases that API without duplicating rules.
 */
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const { spawnSync } = require("child_process");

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

// ── load the vendored engine and the page adapter ───────────────────────────────────────────────
const m = page.match(/\/\* rules:start[\s\S]*?\*\/([\s\S]*?)\/\* rules:end \*\//);
if (!m) { console.log("  ❌  rules:start / rules:end block not found in " + ROTARY); process.exit(1); }
const engineContext = {};
vm.createContext(engineContext);
vm.runInContext(read("js/vendor/community-ai-guide-engine/community-ai-guide-engine.js"), engineContext);
const communityAIGuideEngine = engineContext.CommunityAIGuideEngine;
const ENGINE = communityAIGuideEngine.rotary;
const ctx = { window: { CommunityAIGuideEngine: communityAIGuideEngine } };
vm.createContext(ctx);
vm.runInContext(m[1], ctx);
const { RULESET, TASKS, INPUT_GROUPS, TOOLS, WEB, MEET_KIND, MEET_SENS, MEET_AGREE, BOT_NAME, PERM_ASK, PERSONAL, HARD, V,
  evaluate, record, blankState, encodeState, decodeState } = ENGINE;

section("[0] Shared engine: pinned, vendored, not duplicated");
{
  const lock = JSON.parse(read("js/vendor/community-ai-guide-engine/engine.lock.json"));
  const check = require("./sync-engine").check;
  let syncCheckPassed = false, syncCheckError = "";
  try { syncCheckPassed = check() === true; } catch (error) { syncCheckError = error.message; }
  ok(syncCheckPassed, "the in-process sync check verifies vendored hashes, SRI, lock, and page tag" +
    (syncCheckError ? " (" + syncCheckError + ")" : ""));
  ok(!Object.prototype.hasOwnProperty.call(engineContext, "module"), "the vendored browser artifact loads as a classic script without module");
  ok(lock.version === communityAIGuideEngine.ENGINE_VERSION, "lock version matches the vendored artifact header");
  const aliases = ["TASKS", "INPUT_GROUPS", "TOOLS", "WEB", "MEET_KIND", "MEET_SENS", "MEET_AGREE", "BOT_NAME",
    "PERM_ASK", "PERSONAL", "LABEL", "SR_WORD", "blankState", "evaluate", "record", "encodeState", "decodeState"];
  aliases.forEach((name) => ok(ctx[name] === ENGINE[name], "page adapter " + name + " is the engine's exact member"));
  const tags = [...page.matchAll(/<script\b[^>]*community-ai-guide-engine[^>]*><\/script>/g)];
  ok(tags.length === 1 && tags[0].index < page.indexOf("<!-- art:js:start -->") &&
    tags[0][0].includes('?v=' + lock.files["community-ai-guide-engine.js"].sha256.slice(0, 16)) && tags[0][0].includes('integrity="sha384-'),
  "one SRI-pinned engine script loads before the inline checker");
  ok(!/function evaluate\(|function decodeState\(|function encodeState\(|function record\(|TASK_R|PERM_RULE|GENERAL_FIX|var HARD = \{|function b64/.test(page),
    "the Rotary page contains no copied evaluator or encoding rules");
  ok(/pure data\/functions with no DOM/.test(read("CONTRIBUTING.md")) &&
    !/\bdocument\b|querySelector|innerHTML|createElement|addEventListener/.test(m[1]) &&
    !/\bdocument\b|querySelector|innerHTML|createElement|addEventListener/.test(read("js/vendor/community-ai-guide-engine/community-ai-guide-engine.js")),
  "the documented purity rule keeps the vendored rules and rule adapter free of DOM operations");
  const reviewed = new Date(ENGINE.RULESET.reviewed + "T00:00:00Z").toLocaleDateString("en-GB", {
    day: "numeric", month: "long", year: "numeric", timeZone: "UTC"
  });
  ok(page.includes("Rule set v" + ENGINE.RULESET.version) && page.includes("reviewed " + reviewed),
    "visible ruleset version and review date match the engine");
  ok(fs.existsSync(path.join(ROOT, "js/vendor/community-ai-guide-engine/LICENSE")) &&
    fs.existsSync(path.join(ROOT, "js/vendor/community-ai-guide-engine/NOTICE")),
  "Apache-2.0 LICENSE and NOTICE are vendored beside the artifact");
  const ignored = spawnSync("git", ["check-ignore", "-q", "js/vendor/community-ai-guide-engine/community-ai-guide-engine.js"], { cwd: ROOT });
  ok(ignored.status !== 0, "the vendored engine is not excluded by .gitignore");

  const golden = JSON.parse(read("js/vendor/community-ai-guide-engine/rotary-2026-02.golden.json"));
  let fixtureFailures = 0;
  golden.cases.forEach((fixture) => {
    const result = ENGINE.evaluate(fixture.selections);
    const actual = {
      level: result.level, word: result.word, sub: result.sub, missing: result.missing,
      reasons: result.R.map((r) => ({ l: r.l, t: r.t, sec: r.sec, fix: r.fix })),
      next: result.next, todos: result.todos, dontCount: result.dontCount,
      changeCount: result.changeCount, consented: result.consented
    };
    const expected = fixture.expect;
    const parity = JSON.stringify(actual) === JSON.stringify({
      level: expected.level, word: expected.word, sub: expected.sub, missing: expected.missing,
      reasons: expected.reasons, next: expected.next, todos: expected.todos, dontCount: expected.dontCount,
      changeCount: expected.changeCount, consented: expected.consented
    }) && ENGINE.encodeState(fixture.selections) === expected.code &&
      ENGINE.record(fixture.selections, null, golden.recordDate) === expected.record;
    if (!parity) fixtureFailures++;
  });
  ok(fixtureFailures === 0, golden.cases.length + " golden cases match results, reasons, codes, and records (" + fixtureFailures + " failed)");
  const hostileFailures = golden.hostileCodes.filter((entry) => ENGINE.decodeState(entry.text) !== null).length;
  ok(hostileFailures === 0, golden.hostileCodes.length + " hostile codes are rejected (" + hostileFailures + " accepted)");

  const examplesMatch = page.match(/var EXAMPLES = (\[[\s\S]*?\n  \]);/);
  const examples = examplesMatch && vm.runInNewContext("(" + examplesMatch[1] + ")");
  let exampleFailures = 0;
  if (examples) examples.forEach((example) => {
    const selection = blankState();
    Object.keys(example.s).forEach((key) => {
      if (key === "meet") Object.keys(example.s.meet).forEach((meetKey) => { selection.meet[meetKey] = example.s.meet[meetKey]; });
      else selection[key] = example.s[key];
    });
    const validation = ENGINE.validateSelections(selection);
    if (!validation.valid) {
      exampleFailures++;
      console.log("  ❌  example " + example.label + " has invalid selections: " + validation.errors.join("; "));
    }
  });
  ok(!!examples && exampleFailures === 0, "all " + (examples ? examples.length : 0) + " hard-coded examples pass rotary.validateSelections (" + exampleFailures + " failed)");

  const stubContext = { window: {} };
  vm.createContext(stubContext);
  vm.runInContext(m[1], stubContext);
  const stubValidCode = ENGINE.encodeState(ENGINE.blankState());
  ok(stubContext.evaluate(stubContext.blankState()).level === "none" &&
    stubContext.evaluate(stubContext.blankState()).word === "Checker unavailable" &&
    stubContext.decodeState(stubValidCode) === null && stubContext.encodeState(stubContext.blankState()) === "" &&
    stubContext.record(stubContext.blankState(), null, golden.recordDate) === "",
  "missing engine fails closed: no verdict, codes, or record");
}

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
  const recText = rec.split("\n").filter((l) => !/^Check code: /.test(l)).join("\n");
  ok(!/undefined|null/.test(recText), "the record has no blanks from missing labels");
  const last = rec.split("\n").pop();
  ok(/^Check code: rr1\.[A-Za-z0-9_-]+$/.test(last), "the record ends with a check code, so it can be pasted back");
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
  const scripts = [...html.matchAll(/<script(?![^>]*\bsrc=)(?![^>]*type="application\/(?:ld\+)?json")[^>]*>([\s\S]*?)<\/script>/g)].map((x) => x[1]);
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

section("[11] Returning visitors: check codes and Remember on this device");
{
  // A seeded walk: whatever was chosen, a pasted code gives back a check that evaluates the same.
  let seed = 20261102;
  const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
  const pick = (a) => a[Math.floor(rnd() * a.length)];
  const inputIds = [].concat(...INPUT_GROUPS.map((g) => g[1].map((x) => x[0])));
  const sig = (s) => { const r = evaluate(s); return JSON.stringify([r.level, r.word, r.R.map((x) => x.l + x.t + x.sec), r.missing, r.todos.map((t) => t.t), r.next]); };
  let mismatch = 0, nulls = 0, n = 0;
  for (let i = 0; i < 3000; i++) {
    const s = blankState();
    if (rnd() < 0.9) s.task = pick(TASKS)[0];
    const k = Math.floor(rnd() * 5);
    for (let j = 0; j < k; j++) { const id = pick(inputIds); if (s.inputs.indexOf(id) === -1) s.inputs.push(id); }
    PERSONAL.forEach((p) => { if (s.inputs.indexOf(p) !== -1 && rnd() < 0.8) s.perm[p] = pick(PERM_ASK[p][1])[0]; });
    if (rnd() < 0.7) s.web = pick(WEB)[0];
    if (rnd() < 0.7) s.meet.kind = pick(MEET_KIND)[0];
    if (rnd() < 0.7) s.meet.sens = pick(MEET_SENS)[0];
    if (rnd() < 0.7) s.meet.agree = pick(MEET_AGREE)[0];
    if (rnd() < 0.7) s.bot = pick(BOT_NAME)[0];
    if (rnd() < 0.85) s.tool = pick(TOOLS)[0];
    const back = decodeState("Some notes first\nCheck code: " + encodeState(s) + "\nmore text");
    n++;
    if (!back) { nulls++; continue; }
    if (sig(back) !== sig(s)) mismatch++;
  }
  ok(nulls === 0 && mismatch === 0, "decode(encode(s)) evaluates exactly like s, across " + n + " random checks (" + nulls + " unreadable, " + mismatch + " different)");
  const enc = (o) => "rr1." + Buffer.from(JSON.stringify(o)).toString("base64").replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  ok(decodeState(enc({ t: "social", i: ["public"], o: "licensed" })) !== null, "a hand-built valid code decodes (the encoder is standard base64url)");
  const hostile = [
    ["an unknown task", { t: "hack" }],
    ["an unknown input", { i: ["public", "passwords"] }],
    ["a repeated input", { i: ["public", "public"] }],
    ["a permission for an input not chosen", { i: ["public"], p: { contacts: "yes" } }],
    ["an unknown permission answer", { i: ["minors"], p: { minors: "maybe" } }],
    ["a permission on a non-personal input", { i: ["donors"], p: { donors: "yes" } }],
    ["an unknown tool", { o: "chatgpt" }],
    ["an unknown website answer", { w: "mine" }],
    ["a meeting with the wrong shape", { m: ["live", 0] }],
    ["an unknown meeting answer", { m: ["live", "maybe", 0] }],
    ["an unknown chatbot answer", { b: "sure" }],
    ["an unexpected key", { t: "social", x: 1 }],
    ["markup in a value", { t: "<img src=x onerror=alert(1)>" }],
    ["a prototype key", JSON.parse('{"__proto__": {"task": "social"}}')],
    ["an array", [1, 2, 3]],
    ["a number", 7],
  ];
  hostile.forEach(([label, o]) => ok(decodeState(enc(o)) === null, "a tampered code is refused: " + label));
  ok(decodeState("rr1.!!!!") === null && decodeState("rr1.e") === null, "a code that isn't base64url is refused");
  ok(decodeState("rr1." + "QUFB".repeat(200)) === null, "junk that decodes to non-JSON is refused");
  ok(decodeState("Self-check record with no code in it") === null && decodeState("") === null && decodeState(null) === null, "text with no code is refused");
  ok(decodeState("x".repeat(20001) + encodeState(blankState())) === null, "an oversized paste is refused before parsing");
  const ui = page.slice(page.indexOf("/* ---------- Checker UI"));
  const setItem = ui.indexOf("localStorage.setItem");
  const guard = ui.lastIndexOf("function rememberState", setItem);
  ok(setItem > 0 && guard > 0 && /if \(!rememberBox \|\| !rememberBox\.checked\) return false;/.test(ui.slice(guard, setItem)), "the checker writes to this browser only inside rememberState, which returns unless the box is ticked");
  ok(/if \(!rememberBox \|\| !rememberBox\.checked\) return false;\s*if \(!checkerReady\) return false;/.test(ui.slice(guard, setItem)), "rememberState stores nothing if the shared engine is unavailable");
  ok((ui.match(/localStorage\.setItem/g) || []).length === 1, "and nowhere else");
  ok(/<input type="checkbox" id="rr-remember">/.test(page), "Remember my answers starts unticked");
  ok(/id="rr-forget"/.test(page) && /localStorage\.removeItem\(MEM_KEY\)/.test(ui), "Forget this device clears it");
  ok(/Kept only in this browser, never sent to us/.test(page), "the page says where it's kept");
  ok(/decodeState\(\$\("#rr-paste-in"\)\.value\)/.test(ui) && /That doesn\\u2019t look like a record from this checker\./.test(ui), "pasting a record goes through decodeState, with a plain message when it isn't one");
  ok(/saved \? decodeState\(saved\) : null/.test(ui), "what's remembered is decoded as hostile too");
}

section("[4a] Shipped checker UI: escaping and failure recovery");
{
  const ui = page.slice(page.indexOf("/* ---------- Checker UI"), page.indexOf('// "Want help?":'));
  function fixture({ engine = ENGINE, saved = null } = {}) {
    const nodes = new Map(), writes = [], notices = [], copied = [];
    let removed = false;
    function node(selector) {
      if (!nodes.has(selector)) nodes.set(selector, {
        dataset: {}, handlers: {}, innerHTML: "", textContent: "", checked: false,
        addEventListener(type, handler) { this.handlers[type] = handler; },
        insertAdjacentHTML(position, html) { this.innerHTML += html; }
      });
      return nodes.get(selector);
    }
    const sandbox = {
      window: { CommunityAIGuideEngine: engine ? { rotary: engine } : undefined, localStorage: {
        getItem() { return saved; }, setItem(key, value) { writes.push([key, value]); },
        removeItem() { removed = true; }
      } },
      $: node, $$: () => [], clearTimeout() {}, setTimeout() { return 0; },
      toast(text) { notices.push(text); }, copyText(text) { copied.push(text); }
    };
    vm.createContext(sandbox);
    vm.runInContext(m[1] + ui, sandbox, { timeout: 1000 });
    sandbox.update();
    return { sandbox, node, writes, notices, copied, wasRemoved: () => removed };
  }
  const payload = '<img src=x onerror="alert(1)">&\'';
  const hostileResult = { ...ENGINE.evaluate(blankState()),
    R: [{ l: "ask", t: payload, sec: payload }], missing: [payload],
    next: { t: payload, sec: payload }, todos: [{ t: payload, sec: payload, share: true }]
  };
  const hostile = fixture({ engine: { ...ENGINE, evaluate: () => hostileResult,
    TASKS: [[payload, payload]], INPUT_GROUPS: [[payload, []]],
    SR_WORD: { ...ENGINE.SR_WORD, ask: payload }, LABEL: { ...ENGINE.LABEL, contacts: payload },
    PERM_ASK: { ...ENGINE.PERM_ASK, contacts: [payload, [[payload, payload]]] }
  } });
  hostile.sandbox.state.inputs = ["contacts"];
  hostile.sandbox.update();
  ["#rr-chips-task", "#rr-chips-input", "#rr-perm-list", "#rr-next-step", "#rr-reasons", "#rr-todos"].forEach((selector) => {
    const html = hostile.node(selector).innerHTML;
    ok(html.includes("&lt;img") && !html.includes("<img") && !html.includes(payload),
      selector + " escapes hostile engine text and attributes before insertion");
  });
  for (const decoded of [{ task: "social" }, { ...blankState(), inputs: ["unknown"] }, { ...blankState(), meet: null }]) {
    const f = fixture({ saved: "bad", engine: { ...ENGINE, decodeState: () => decoded } });
    ok(f.sandbox.state.task === null && !f.node("#rr-remember").checked && f.wasRemoved(),
      "malformed decoded state is rejected without interrupting checker startup");
  }
  const throws = () => { throw new Error("engine failure"); };
  const decodeFailure = fixture({ saved: "bad", engine: { ...ENGINE, decodeState: throws } });
  ok(decodeFailure.wasRemoved() && decodeFailure.sandbox.state.task === null,
    "a decoder exception cannot block the rest of page startup");
  const evaluationFailure = fixture({ saved: "good", engine: { ...ENGINE, decodeState: blankState, evaluate: throws } });
  ok(evaluationFailure.node("#rr-vword").textContent === "Checker unavailable" &&
    evaluationFailure.node("#rr-record-btn").disabled && !evaluationFailure.wasRemoved(),
    "evaluation exceptions fail closed without deleting a valid remembered record");
  const encodingFailure = fixture({ engine: { ...ENGINE, encodeState: throws } });
  encodingFailure.node("#rr-remember").checked = true;
  encodingFailure.node("#rr-remember").handlers.change();
  ok(!encodingFailure.node("#rr-remember").checked && !encodingFailure.writes.length &&
    encodingFailure.notices.at(-1).includes("could not be saved"),
    "an encoding failure never claims that answers were saved");
  const recordFailure = fixture({ engine: { ...ENGINE, record: throws } });
  recordFailure.sandbox.state = { ...blankState(), task: "social", inputs: ["public"], tool: "licensed" };
  recordFailure.node("#rr-record-btn").handlers.click();
  ok(!recordFailure.copied.length && recordFailure.node("#rr-record-btn").disabled &&
    recordFailure.notices.at(-1).includes("No record was copied"),
    "a record exception disables output instead of copying an invalid record");
  const missing = fixture({ engine: null, saved: "good" });
  missing.node("#rr-paste-load").handlers.click();
  ok(missing.node("#rr-paste-load").disabled && missing.node("#rr-remember").disabled &&
    missing.node("#rr-paste-msg").textContent.includes("Checker unavailable") && !missing.wasRemoved(),
    "an unavailable engine disables load/remember and preserves existing storage without calling a record malformed");
}
{
  const g = read(GUIDE);
  const js = g.slice(g.indexOf("/* ---------- returning visitors"));
  ok(/id="ag-remember" data-keys="'\+esc\(top\.join\(","\)\)\+'"/.test(g), "Wren offers Remember beside the three next steps, carrying only their keys");
  ok(/JSON\.stringify\(\{ k:clean, d:iso \}\)/.test(js) && (g.match(/localStorage\.setItem/g) || []).length === 1, "it stores only next-step keys and a date, in one place");
  ok(/hasOwnProperty\.call\(NEXT, k\)/.test(js) && /\^\\d\{4\}-\\d\{2\}-\\d\{2\}\$/.test(js), "saved keys are checked against the page's own list, and the date's shape too");
  const handler = g.slice(g.indexOf('if (e.target.id === "ag-remember")'), g.indexOf('if (e.target.id === "ag-remember")') + 400);
  ok(/if \(e\.target\.checked\) \{ saveSteps/.test(handler), "Wren saves only when the box is ticked");
  ok(/Last time \('\+esc\(when\)\+'\), Wren suggested:/.test(js) && /id="ag-forget"/.test(js), "a returning visitor sees last time's steps, with Forget");
  ok(/stepCard\(k, returnNote\(when, sv\.k\)\)/.test(js) && /My earlier answers weren't kept, only these suggestions/.test(js), "a remembered “talk” card emails what was kept, not an empty summary");
  ok(/unless|If you tick Remember, this browser keeps only the next steps Wren suggested, never your words/.test(g), "the privacy line stays true: only the suggested steps, never words");
}

section("[12] The learning front door");
{
  const door = read("learning/index.html");
  ok(/Is this for a Rotary club or another group\?/.test(door), "it asks one question first");
  ok(/href="\/learning\/ai-for-rotarians\/"/.test(door) && /href="\/learning\/ai-for-rotarians\/qr-card\.pdf"/.test(door), "a Rotary club goes to the checker, with its card");
  ok(/href="\/learning\/ai-guide\/"/.test(door) && /href="\/learning\/ai-guide\/qr-card\.pdf"/.test(door), "another group goes to Wren, with the any-group card");
  ok(/href="\/learning\/ai-policy-10-questions\/"/.test(door), "the policy quiz is listed too");
  const tail = door.slice(door.indexOf('class="ld-next"'), door.indexOf("</main>"));
  ok((tail.match(/class="ld-btn"/g) || []).length === 1, "the page ends on one next step");
  ok(/Created using AI tools/.test(door) && /not operated or endorsed by Rotary International/.test(door), "it carries the AI disclosure and the independence line");
  ok(/<url><loc>https:\/\/www\.aigovops-foundation\.com\/learning\/<\/loc>/.test(read("sitemap.xml")), "it's in the sitemap");
}

section("[13] Delete my data (site page)");
{
  const dd = read("delete-my-data.html");
  const csp = (dd.match(/http-equiv="Content-Security-Policy" content="([^"]+)"/) || [])[1] || "";
  ok(/connect-src[^;]*https:\/\/community\.aigovops-foundation\.com/.test(csp), "its CSP lets it reach the community API");
  ok(/var API = "https:\/\/community\.aigovops-foundation\.com\/api\/erase";/.test(dd), "it calls the erase API on the community host");
  ok(/<meta name="robots" content="noindex" \/>/.test(dd) && !/delete-my-data/.test(read("sitemap.xml")), "it's noindex and kept out of the sitemap");
  ok(/location\.hash/.test(dd) && /history\.replaceState\(null, "", location\.pathname\)/.test(dd), "it reads the token from the URL fragment and clears it at once");
  ok(!/location\.search|URLSearchParams|[?&]t=/.test(dd), "it never reads or builds a token in a query string");
  ok(/id="dd-website" name="website"/.test(dd) && /website:\$\("#dd-website"\)\.value/.test(dd), "it sends the honeypot field");
  ok(/post\("\/request"/.test(dd) && /post\("\/preview"/.test(dd) && /post\("\/confirm"/.test(dd), "it uses the three routes: request, preview, confirm");
  ok(/if \(res\.status === 200\) token = "";/.test(dd) && !/status === 500 && d\.deleted\)\) token/.test(dd), "the link is dropped only on a full receipt: after a partial one the server keeps it for 7 days, so the page does too");
  ok(/id="dd-confirm">Try again</.test(dd), "a partial receipt offers Try again with the same link");
  ok(!/Courier New/.test(dd), "it uses the design system's mono face, not Courier New");
  const js = dd.slice(dd.indexOf('var API = "https://community'));
  const inner = js.match(/innerHTML = [^;]+;/g) || [];
  // Strip what's safe (esc(...), list(...) which escapes each item, and length checks), then no raw server field may remain.
  const raw = (x) => x.replace(/esc\([^)]*\)|list\([^)]*\)/g, "").replace(/\bd\.(\w+) && d\.\1\.length/g, "");
  ok(inner.length >= 3 && inner.every((x) => !/res\.d\.|d\.(address|error|deleted|outside|failed|message)/.test(raw(x))), "every server string reaching the page goes through esc()");
  ok(/function list\(items\)\{[\s\S]{0,160}esc\(x\)/.test(dd), "list() escapes each item");
  ok(/Delete all of this/.test(dd) && /Nothing happens until you press the button/.test(dd), "nothing happens until the button, and the page says so");
  ok(/Forget me/.test(dd) && /no name or address/.test(dd), "it mentions Forget me and the signed log's anonymous entry");
  const priv = read("privacy.html");
  ok((priv.match(/delete-my-data\.html/g) || []).length >= 2, "the privacy page links it, including from the voice-memo bullet");
  ok(/Remember on this device/.test(priv), "the privacy page explains Remember on this device");
}

section("[14] Legacy Wren consent gate");
{
  const result = spawnSync(process.execPath, [path.join(ROOT, "scripts/test-wren-consent.js")], {
    cwd: ROOT, encoding: "utf8", maxBuffer: 2 * 1024 * 1024
  });
  if (result.stdout) process.stdout.write(result.stdout);
  if (result.stderr) process.stderr.write(result.stderr);
  ok(!result.error && result.status === 0, "the Wren consent VM suite passes" +
    (result.error ? " (" + result.error.message + ")" : result.status !== 0 ? " (exit " + result.status + ")" : ""));
}

section("[15] App prototype");
{
  const buildCheck = spawnSync("python3", [path.join(ROOT, "design/app-prototype/build.py"), "--check"], {cwd: ROOT, encoding: "utf8"});
  ok(!buildCheck.error && buildCheck.status === 0, "the generated prototype matches every current build input");
  const proto = path.join(ROOT, "design/app-prototype/index.html");
  ok(fs.existsSync(proto), "the app prototype is built");
  const html = fs.readFileSync(proto, "utf8");
  const rx = /\/\* rules:start[\s\S]*?\/\* rules:end \*\//;
  ok(html.match(rx) && html.match(rx)[0] === page.match(rx)[0], "the prototype runs exactly the checker's current rules (rebuild with design/app-prototype/build.py)");
  ok(/<meta name="robots" content="noindex">/.test(html), "the prototype is noindex");
  ok(/Not in the App Store or Google Play yet/.test(html) && /Sample reply for this demo/.test(html), "the prototype says it's a prototype and labels Wren's sample reply");
  const js = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]).join("\n");
  let parses = true; try { new Function(js); } catch (e) { parses = false; }
  ok(parses, "the prototype's script parses");
  const embedded = html.match(/\/\* shared-engine:start \*\/\n([\s\S]*?)\n\/\* shared-engine:end \*\//);
  ok(embedded && embedded[1] === read("js/vendor/community-ai-guide-engine/community-ai-guide-engine.js"),
     "the prototype embeds the exact pinned engine, including in its standalone artifact");
  ok(html.includes(read("js/vendor/community-ai-guide-engine/LICENSE")) &&
     html.includes(read("js/vendor/community-ai-guide-engine/NOTICE")), "embedded engine carries its LICENSE and NOTICE");
  const bootstrap = js.split("/* ===== end of rules ===== */")[0];
  const protoContext = {};
  protoContext.window = protoContext;
  let bootError = "";
  try { vm.runInNewContext(bootstrap, protoContext); } catch (error) { bootError = error.message; }
  const protoEngine = protoContext.CommunityAIGuideEngine?.rotary;
  ok(!bootError && protoEngine && protoContext.evaluate === protoEngine.evaluate &&
     protoContext.RULESET === protoEngine.RULESET && protoContext.evaluate(protoContext.blankState()).level === "none",
     "the standalone prototype boots the shared checker and rule-set metadata without network access" + (bootError ? " (" + bootError + ")" : ""));
  // Devin review #209: the page is reachable on the live site, so it must never send a real deletion request.
  ok(/var SERVER = new URLSearchParams\(location\.search\)\.get\("server"\) === "1";/.test(html) && /if \(!SERVER\) \{ A\.demo = true;/.test(html),
     "Delete my data calls a server only when the recorder asks (?server=1); otherwise it's demo data");
  ok(/Demo: this prototype doesn\\u2019t send anything or delete any data\./.test(html) && /Demo receipt: nothing was deleted\./.test(html), "demo mode says so on the form and on the receipt");
  ok(/if \(d\.partial\)/.test(html) && /data-act="confirm">Try again</.test(html), "a partial deletion shows what's left and offers Try again with the same link");
  ok(/remember:false/.test(html) && /localStorage\.setItem\(STORE_KEY, encodeState\(S\)\)/.test(html) && /function saveCheck\(\)\{ if \(!A\.remember\) return;/.test(html),
     "Remember is opt-in and stores only the checker's own encoded state");
  const rec = read("design/app-prototype/record.js");
  ok(/startsWith\(ROOT \+ path\.sep\)/.test(rec) && /&server=1/.test(rec), "the recorder never serves files outside the repo, and is the only thing that turns the server on");
}

section("[15] Resource guide");
{
  const rg = read("learning/resources/index.html");
  ok(/https:\/\/aigovops\.substack\.com\//.test(rg), "links the Substack newsletter");
  ok(/https:\/\/luma\.com\/aigovops/.test(rg), "links the monthly meetings on Luma");
  ok(/href="\/members\.html"/.test(rg), "links membership");
  ok(/mailto:bob\.rapp@aigovops\.community\?cc=ken\.johnston@aigovops\.community&amp;subject=Introduction%20request/.test(rg), "introductions go to Bob with Ken copied");
  ok(/Created using AI tools/.test(rg) && /isn't an endorsement/.test(rg), "carries the AI disclosure and says a listing isn't an endorsement");
  ok(!/innerHTML/.test(rg) && /box\.textContent = /.test(rg), "the next meeting (third-party text) is shown with textContent, never innerHTML");
  ok(/\^https:\\\/\\\/\(luma\\\.com\|lu\\\.ma\)\\\//.test(rg), "the next-meeting link must be a Luma URL");
  const scripts = [...rg.matchAll(/<script(?![^>]*\bsrc=)(?![^>]*type="application\/(?:ld\+)?json")[^>]*>([\s\S]*?)<\/script>/g)].map((x) => x[1]);
  let bad = ""; scripts.forEach((code) => { try { new vm.Script(code); } catch (e) { bad = e.message; } });
  ok(!bad, "every inline script parses" + (bad ? " (" + bad + ")" : ""));
  ok(!/<b>Next<\/b>/.test(rg) && !/>Register on Luma</.test(rg) && /data-upcoming="/.test(rg),
     "nothing in the static speaker history says Next or Register; that comes from data-upcoming and expires on its own (Devin review #210)");
  ok(/href="\/learning\/resources\/"/.test(read("learning/index.html")), "the learning front door links the resource guide");
  ok(/<loc>https:\/\/www\.aigovops-foundation\.com\/learning\/resources\/<\/loc>/.test(read("sitemap.xml")), "the resource guide is in the sitemap");
}

section("[16] University AI courses");
{
  const uc = read("learning/university-ai-courses/index.html");
  const cards = (uc.match(/class="uc-card"/g) || []).length;
  ok(cards >= 3, "lists the courses as cards (" + cards + ")");
  ok(/id="bachelors"/.test(uc) && /id="masters"/.test(uc) && /id="phd"/.test(uc), "lays out three programs: Bachelor's, Master's and PhD level");
  ok((uc.match(/class="uc-cap"/g) || []).length === 3 && /practice\.aigovops-foundation\.com\/levels\/100-begin\/WORKSHEET\.html/.test(uc),
     "every program ends in a capstone, and the first one runs through Practice Level 100");
  ok(/not degrees/.test(uc) && /no degree/.test(uc), "says plainly, twice, that these programs are not degrees");
  ok(/class="uc-switch" id="uc-switch"[^>]*hidden/.test(uc), "the program switch starts hidden, so the page is whole without script");
  const ucScripts = [...uc.matchAll(/<script(?![^>]*\bsrc=)(?![^>]*type="application\/(?:ld\+)?json")[^>]*>([\s\S]*?)<\/script>/g)].map((x) => x[1]);
  let ucBad = ""; ucScripts.forEach((code) => { try { new vm.Script(code); } catch (e) { ucBad = e.message; } });
  ok(!ucBad && !/innerHTML/.test(uc), "the inline script parses and never writes innerHTML" + (ucBad ? " (" + ucBad + ")" : ""));
  const ext = [...uc.matchAll(/<a\s[^>]*href="(https?:[^"]*)"[^>]*>/g)];
  ok(ext.every((m) => m[1].startsWith("https://")), "every outside link is https");
  ok(ext.filter((m) => !/aigovops-foundation\.com/.test(m[1])).every((m) => /target="_blank"/.test(m[0]) && /rel="noopener"/.test(m[0])),
     "every outside link opens in a new tab with rel=noopener");
  ok((uc.match(/class="uc-free"/g) || []).length === cards && (uc.match(/class="uc-rank">QS /g) || []).length === cards,
     "every card says what is free and the university's QS rank");
  ok(/https:\/\/www\.qs\.com\//.test(uc) && /checked on \d{1,2} \w+ \d{4}/.test(uc), "names the ranking source and the date the links were checked");
  ok(/Created using AI tools/.test(uc) && /isn't an endorsement/.test(uc), "carries the AI disclosure and says a listing isn't an endorsement");
  ok(!/how-ai-works/i.test(uc), "does not link the private How AI Works repo");
  ok(/class="uc-next"[\s\S]*?class="uc-btn[ "][^>]*gate-check\.html/.test(uc), "ends on one next step: the Gate Check");
  ok(/href="\/learning\/university-ai-courses\/"/.test(read("academy.html")), "the Academy's Learn door links it");
  ok(/href="\/learning\/university-ai-courses\/"/.test(read("learning/index.html")), "the learning front door links it");
  ok(/<loc>https:\/\/www\.aigovops-foundation\.com\/learning\/university-ai-courses\/<\/loc>/.test(read("sitemap.xml")), "it is in the sitemap");
}

section("Academy Labs row");
{
  const row = (read("academy.html").match(/<li><span>Labs:<\/span>[\s\S]*?<\/li>/) || [""])[0];
  const names = [...row.matchAll(/<a\s[^>]*>([^<]*)<\/a>/g)].map((m) => m[1]);
  ok(row !== "", "academy.html has a Labs row");
  ok(!/openclaw/i.test(row), "the Labs row no longer links OpenClaw");
  ok(names.join(",") === "Beacon,Umbrella,Lantern,Yes-Gate,Vendor RFI", "the Labs row keeps Beacon, Umbrella, Lantern, Yes-Gate, Vendor RFI in order");
  ok(!/·\s*·/.test(row) && !/·\s*<\/li>/.test(row), "no doubled or trailing separator dot");
}

console.log("\nLEARNING: " + pass + " passed, " + fail + " failed");
process.exit(fail ? 1 : 0);
