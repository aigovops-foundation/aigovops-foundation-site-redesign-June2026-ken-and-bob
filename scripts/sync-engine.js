#!/usr/bin/env node
"use strict";

const crypto = require("crypto");
const fs = require("fs");
const path = require("path");
const { spawnSync } = require("child_process");

const ROOT = path.join(__dirname, "..");
const VENDOR = path.join(ROOT, "js/vendor/community-ai-guide-engine");
const PAGE = path.join(ROOT, "learning/ai-for-rotarians/index.html");
const FILES = {
  "community-ai-guide-engine.js": "dist/community-ai-guide-engine.js",
  "rotary-2026-02.golden.json": "fixtures/rotary-2026-02.golden.json",
  "LICENSE": "LICENSE",
  "NOTICE": "NOTICE"
};

function hash(data, algorithm) {
  return crypto.createHash(algorithm || "sha256").update(data).digest("hex");
}

function git(engine, args) {
  const result = spawnSync("git", ["-C", engine].concat(args), { encoding: "utf8", maxBuffer: 16 * 1024 * 1024 });
  if (result.status !== 0) throw new Error(result.stderr.trim() || "git command failed");
  return result.stdout;
}

function check(enginePath) {
  const lock = JSON.parse(fs.readFileSync(path.join(VENDOR, "engine.lock.json"), "utf8"));
  const page = fs.readFileSync(PAGE, "utf8");
  const artifact = fs.readFileSync(path.join(VENDOR, "community-ai-guide-engine.js"));
  Object.keys(FILES).forEach(function (name) {
    const data = fs.readFileSync(path.join(VENDOR, name));
    if (hash(data) !== lock.files[name].sha256) throw new Error(name + " SHA-256 does not match engine.lock.json");
    if (enginePath && data.compare(Buffer.from(git(enginePath, ["show", lock.commit + ":" + FILES[name]]))) !== 0) {
      throw new Error(name + " differs from pinned engine commit");
    }
  });
  if ("sha384-" + crypto.createHash("sha384").update(artifact).digest("base64") !== lock.sri) throw new Error("SRI does not match engine.lock.json");
  const tag = new RegExp('<script src="/js/vendor/community-ai-guide-engine/community-ai-guide-engine\\.js\\?v=' +
    lock.files["community-ai-guide-engine.js"].sha256.slice(0, 16) + '" integrity="' + lock.sri.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + '"></script>');
  if (!tag.test(page) || page.indexOf(tag.exec(page)[0]) > page.indexOf("<!-- art:js:start -->")) throw new Error("Rotary engine script tag is missing, mismatched, or misplaced");
  return true;
}

function main(argv) {
  if (argv.indexOf("--check") !== -1) {
    const e = argv.indexOf("--engine");
    check(e === -1 ? null : path.resolve(argv[e + 1]));
    console.log("sync-engine: pinned files, SRI, and page tag are consistent");
    return;
  }
  const ei = argv.indexOf("--engine");
  if (ei === -1 || !argv[ei + 1]) throw new Error("usage: node scripts/sync-engine.js --engine <path> [--ref <commit-ish>]");
  const engine = path.resolve(argv[ei + 1]);
  const ri = argv.indexOf("--ref");
  const ref = ri === -1 ? "HEAD" : argv[ri + 1];
  const commit = git(engine, ["rev-parse", ref]).trim();
  const pkg = JSON.parse(git(engine, ["show", commit + ":package.json"]));
  const instance = JSON.parse(git(engine, ["show", commit + ":instances/rotary-2026-02.json"]));
  fs.mkdirSync(VENDOR, { recursive: true });
  const files = {};
  Object.keys(FILES).forEach(function (name) {
    const data = Buffer.from(git(engine, ["show", commit + ":" + FILES[name]]));
    fs.writeFileSync(path.join(VENDOR, name), data);
    files[name] = { source: FILES[name], sha256: hash(data) };
  });
  const artifact = fs.readFileSync(path.join(VENDOR, "community-ai-guide-engine.js"));
  const lock = {
    package: pkg.name,
    version: pkg.version,
    repo: "aigovops-foundation/community-ai-guide-engine",
    commit: commit,
    ruleset: { id: instance.ruleset.id, version: instance.ruleset.version, reviewed: instance.ruleset.reviewed },
    files: files,
    sri: "sha384-" + crypto.createHash("sha384").update(artifact).digest("base64"),
    syncedBy: "node scripts/sync-engine.js"
  };
  fs.writeFileSync(path.join(VENDOR, "engine.lock.json"), JSON.stringify(lock, null, 2) + "\n");
  let page = fs.readFileSync(PAGE, "utf8");
  const tag = '<script src="/js/vendor/community-ai-guide-engine/community-ai-guide-engine.js?v=' + files["community-ai-guide-engine.js"].sha256.slice(0, 16) +
    '" integrity="' + lock.sri + '"></script>\n';
  page = page.replace(/<script src="\/js\/vendor\/community-ai-guide-engine\/community-ai-guide-engine\.js\?v=[^"]*" integrity="[^"]*"><\/script>\n?/, "");
  page = page.replace("<!-- art:js:start -->", tag + "<!-- art:js:start -->");
  fs.writeFileSync(PAGE, page);
  check(null);
  console.log("synced engine " + commit);
}

if (require.main === module) {
  try { main(process.argv.slice(2)); }
  catch (error) { console.error("sync-engine: " + error.message); process.exit(1); }
}
module.exports = { check: check };
