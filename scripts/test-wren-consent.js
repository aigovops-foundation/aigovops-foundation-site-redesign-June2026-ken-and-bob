#!/usr/bin/env node
"use strict";

const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const { createHash } = require("crypto");

const ROOT = path.join(__dirname, "..");
const PAGE_PATH = path.join(ROOT, "learning/ai-guide/index.html");
const PAGE = fs.readFileSync(PAGE_PATH, "utf8");
const SCRIPT = PAGE.match(/<!-- art:js:start -->\s*<script>([\s\S]*?)<\/script>\s*<!-- art:js:end -->/);
const GREETING = PAGE.match(/var GREET = "([^"]+)";/)[1];
// Protected-flow bytes from 393f4b7; available even in a shallow CI checkout.
const BASE_HASHES = {
  callForm: "6b99b806992d20128b633b966ba979795271b3c6f9227a59f0f0bde6baca398d",
  callBody: "898ea37372075f7ca0cf53ed08e86f5a8e9f822ba953aea0109564c1b5340a7b",
  wireCall: "84706cc2027218a1f0d95a95aaf04f6f9fc52ccfda40a053fb827052fbc274f2",
  uploadForm: "3a70ea5287bd9bddc301a03316be474d5f02249228eb09298a391802e51771ec",
  startRec: "523614f30f027709ce5b5beaadadd12fa69d1f82f19fe3c768c72fec098f38a9",
  stopRec: "bd145229283cdcedd0cec1f5f1334c9ca490bcf908eaadc8ccad7c52e10dfd08",
  sendUpload: "f4d97f6d0f428280c22e976327f13b3e143db5d6fe0b3988618e23b81449456b",
  deleteMemo: "0694843ea733115d3e6e007a0d93a1b9558fd6dd152da6ff309719e0c0490cbb",
  request: "c12d0e3e7448e286a4cf79015e30e72c1b73d69e491b37668dd7199a8864961c",
  callButton: "520ac7aa2038af96dcdf52240147ab6ba85b4a6b8a5493e1ece087be786029b0",
  donation: "5bc8b9722d85acb37d7b0a40eb7f44f2853786f3f99e1d3866da76497ea1bb8d"
};
let passed = 0;
let failed = 0;

function attributes(tag) {
  const result = {};
  const re = /([^\s=/>]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?/g;
  let match;
  while ((match = re.exec(tag))) {
    const key = match[1];
    if (key === "button" || key === "input" || key === "textarea" || key === "label" || key === "a" ||
        key === "div" || key === "p" || key === "span" || key === "ol" || key === "li") continue;
    result[key] = match[2] !== undefined ? match[2] : match[3] !== undefined ? match[3] : match[4] !== undefined ? match[4] : "";
  }
  return result;
}

function makeEnv(savedSteps) {
  let chatHtml = "";
  let lastHtml = "";
  let timerId = 0;
  let elementId = 0;
  const chatListeners = {};
  const elements = new Map();
  const timers = new Map();
  const fetchCalls = [];
  const recognitionInstances = [];
  const storageWrites = [];
  const pageListeners = {};
  const lastBoxListeners = {};
  const saved = new Map();
  if (savedSteps) saved.set("ag-next-v1", JSON.stringify(savedSteps));
  const counts = { fetch: 0, srConstruct: 0, srStart: 0, srAbort: 0, speak: 0, cancel: 0, abort: 0 };

  function FakeElement(attrs) {
    const item = this;
    item.attrs = Object.assign({}, attrs);
    item.id = item.attrs.id || "";
    item.dataset = {};
    Object.keys(item.attrs).forEach(function (key) {
      if (key.indexOf("data-") === 0) {
        const name = key.slice(5).replace(/-([a-z])/g, function (_, letter) { return letter.toUpperCase(); });
        item.dataset[name] = item.attrs[key];
      }
    });
    item.value = attrs.value || "";
    item.checked = Object.prototype.hasOwnProperty.call(item.attrs, "checked");
    item.disabled = Object.prototype.hasOwnProperty.call(item.attrs, "disabled");
    item.hidden = false;
    item.textContent = "";
    item.href = item.attrs.href || "";
    item.style = {};
    item.files = null;
    item.scrollIntoView = function () {};
    item.focus = function () {};
    item.addEventListener = function (type, callback) {
      item.listeners = item.listeners || {};
      (item.listeners[type] = item.listeners[type] || []).push(callback);
    };
    item.setAttribute = function (key, value) {
      item.attrs[key] = String(value);
      if (key === "id") item.id = String(value);
      if (key === "href") item.href = String(value);
      if (key.indexOf("data-") === 0) item.dataset[key.slice(5).replace(/-([a-z])/g, function (_, letter) { return letter.toUpperCase(); })] = String(value);
      if (key === "disabled") item.disabled = value !== false;
    };
    item.getAttribute = function (key) { return Object.prototype.hasOwnProperty.call(item.attrs, key) ? item.attrs[key] : null; };
    item.closest = function (selector) { return matches(item, selector) ? item : null; };
    return item;
  }

  function matches(item, selector) {
    if (selector.charAt(0) === "#") return item.id === selector.slice(1);
    const attr = selector.match(/^\[([a-z0-9-]+)(?:=["']?([^"'\]]+)["']?)?\]$/i);
    if (!attr) return false;
    return Object.prototype.hasOwnProperty.call(item.attrs, attr[1]) &&
      (attr[2] === undefined || item.attrs[attr[1]] === attr[2]);
  }

  function fromTag(tag) {
    const attrs = attributes(tag);
    const key = attrs.id ? "id:" + attrs.id : "tag:" + (++elementId);
    let item = elements.get(key);
    if (!item) {
      item = new FakeElement(attrs);
      elements.set(key, item);
    } else {
      const oldValue = item.value;
      const oldChecked = item.checked;
      item.attrs = Object.assign({}, attrs);
      item.id = attrs.id || item.id;
      item.dataset = {};
      Object.keys(attrs).forEach(function (name) {
        if (name.indexOf("data-") === 0) item.dataset[name.slice(5).replace(/-([a-z])/g, function (_, letter) { return letter.toUpperCase(); })] = attrs[name];
      });
      item.disabled = Object.prototype.hasOwnProperty.call(attrs, "disabled");
      item.checked = Object.prototype.hasOwnProperty.call(attrs, "checked") || oldChecked;
      item.value = oldValue;
      if (attrs.href) item.href = attrs.href;
    }
    return item;
  }

  function tags(html) { return html.match(/<[a-z][^>]*>/gi) || []; }
  function findIn(html, selector) {
    for (const tag of tags(html)) {
      const item = fromTag(tag);
      if (matches(item, selector)) return item;
    }
    return null;
  }

  const chat = new FakeElement({ id: "ag-chat" });
  Object.defineProperty(chat, "innerHTML", { get: function () { return chatHtml; }, set: function (value) { chatHtml = String(value); } });
  chat.addEventListener = function (type, callback) { (chatListeners[type] = chatListeners[type] || []).push(callback); };
  chat.querySelector = function (selector) { return findIn(chatHtml, selector); };
  chat.insertAdjacentHTML = function (_, value) { chatHtml += value; };
  Object.defineProperty(chat, "lastElementChild", { get: function () { return { scrollIntoView: function () {} }; } });

  const lastBox = new FakeElement({ id: "ag-last" });
  Object.defineProperty(lastBox, "innerHTML", { get: function () { return lastHtml; }, set: function (value) { lastHtml = String(value); } });
  lastBox.addEventListener = function (type, callback) { (lastBoxListeners[type] = lastBoxListeners[type] || []).push(callback); };
  const toast = new FakeElement({ id: "ag-toast" });
  toast.hidden = true;

  const document = {
    querySelector: function (selector) {
      if (selector === "#ag-chat") return chat;
      if (selector === "#ag-last") return lastBox;
      if (selector === "#ag-toast") return toast;
      return findIn(chatHtml, selector) || findIn(lastHtml, selector);
    },
    querySelectorAll: function (selector) {
      const list = [];
      tags(chatHtml).forEach(function (tag) {
        const item = fromTag(tag);
        if (matches(item, selector)) list.push(item);
      });
      return list;
    },
    addEventListener: function () {}
  };

  function MockRecognition() {
    counts.srConstruct++;
    this.start = function () { counts.srStart++; };
    this.abort = function () { counts.srAbort++; };
    this.stop = function () {};
    recognitionInstances.push(this);
  }
  function MockAbortController() {
    const controller = this;
    this.signal = { aborted: false };
    this.abort = function () { if (!controller.signal.aborted) counts.abort++; controller.signal.aborted = true; };
  }
  const speechSynthesis = {
    speak: function () { counts.speak++; },
    cancel: function () { counts.cancel++; }
  };
  const localStorage = {
    getItem: function (key) { return saved.has(key) ? saved.get(key) : null; },
    setItem: function (key, value) { storageWrites.push({ key: String(key), value: String(value) }); saved.set(String(key), String(value)); },
    removeItem: function (key) { storageWrites.push({ key: String(key), remove: true }); saved.delete(String(key)); }
  };
  const window = {
    SpeechRecognition: MockRecognition,
    webkitSpeechRecognition: null,
    speechSynthesis: speechSynthesis,
    AbortController: MockAbortController,
    localStorage: localStorage,
    addEventListener: function (name, callback) { pageListeners[name] = callback; }
  };
  function fetchMock(url, options) {
    counts.fetch++;
    return new Promise(function (resolve, reject) {
      fetchCalls.push({
        url: url,
        options: options,
        resolve: function (body, ok) { resolve({ ok: ok !== false, json: function () { return Promise.resolve(body); } }); },
        reject: reject
      });
    });
  }
  const sandbox = {
    window: window,
    document: document,
    navigator: { language: "en-US", clipboard: { writeText: function () { return Promise.resolve(); } } },
    location: { hostname: "www.aigovops-foundation.com" },
    fetch: fetchMock,
    AbortController: MockAbortController,
    SpeechSynthesisUtterance: function (text) { this.text = text; },
    setTimeout: function (callback, delay) { const id = ++timerId; timers.set(id, { callback: callback, delay: delay }); return id; },
    clearTimeout: function (id) { timers.delete(id); },
    setInterval: function (callback, delay) { const id = ++timerId; timers.set(id, { callback: callback, delay: delay, interval: true }); return id; },
    clearInterval: function (id) { timers.delete(id); },
    console: console,
    Date: Date
  };
  vm.createContext(sandbox);
  vm.runInContext(SCRIPT[1], sandbox, { filename: "learning/ai-guide/index.html#art:js" });

  function target(attrs) { return new FakeElement(attrs); }
  function dispatch(type, attrs) {
    const event = { target: target(attrs), key: attrs.key, shiftKey: !!attrs.shiftKey, resultIndex: attrs.resultIndex,
      results: attrs.results, error: attrs.error, preventDefault: function () { event.defaultPrevented = true; } };
    (chatListeners[type] || []).forEach(function (listener) { listener(event); });
    return event;
  }
  return {
    chat: chat,
    counts: counts,
    fetchCalls: fetchCalls,
    recognitionInstances: recognitionInstances,
    storageWrites: storageWrites,
    timers: timers,
    pageListeners: pageListeners,
    lastBoxListeners: lastBoxListeners,
    document: document,
    text: function () { return chatHtml.replace(/<[^>]*>/g, " ").replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&(?:#0*39|apos);/gi, "'").replace(/\s+/g, " "); },
    click: function (id) { return dispatch("click", { id: id }); },
    mode: function (value) { return dispatch("click", { "data-mode": value }); },
    one: function (value) { return dispatch("click", { "data-one": value }); },
    multi: function (value) { return dispatch("click", { "data-multi": value }); },
    keydown: function (id, value) { return dispatch("keydown", { id: id, value: value, key: "Enter", shiftKey: false }); },
    resolve: function (index, body, ok) { fetchCalls[index].resolve(body, ok); },
    pagehide: function () { if (pageListeners.pagehide) pageListeners.pagehide({ type: "pagehide" }); },
    pageshow: function (persisted) { if (pageListeners.pageshow) pageListeners.pageshow({ type: "pageshow", persisted: persisted }); },
    runTimer: function (delay) {
      for (const [id, timer] of timers) {
        if (delay === undefined || timer.delay === delay) {
          timers.delete(id);
          timer.callback();
          return true;
        }
      }
      return false;
    },
    setValue: function (selector, value) { const item = document.querySelector(selector); if (item) item.value = value; return item; }
  };
}

function hasId(html, id) { return new RegExp("\\bid=[\"']" + id + "[\"']").test(html); }
async function flush() {
  await Promise.resolve();
  await Promise.resolve();
  await new Promise(function (resolve) { setImmediate(resolve); });
  await Promise.resolve();
}
function approveChat(env) { env.mode("chat"); env.click("ag-consent-yes"); }
function approveTalk(env) { env.mode("talk"); env.click("ag-consent-yes"); }
function send(env, message) { env.setValue("#ag-msg", message); env.click("ag-send"); }
function finishQuickQuestions(env) {
  env.mode("steps");
  env.one("nonprofit");
  env.one("none");
  env.one("no");
  env.one("nobody");
  env.multi("privacy");
  env.click("ag-multigo");
  env.one("policy");
  env.click("ag-skip");
}
function startRecognition(env) {
  env.click("ag-mic");
  return env.recognitionInstances[env.recognitionInstances.length - 1];
}
function finalResult(recognition, text) {
  if (recognition.onresult) recognition.onresult({ resultIndex: 0, results: [{ isFinal: true, 0: { transcript: text } }] });
}
function assertUnchanged(name, text) {
  assert.ok(typeof text === "string", name + " is present");
  assert.strictEqual(createHash("sha256").update(text).digest("hex"), BASE_HASHES[name], name + " is unchanged");
}
function pageFunctions(name) {
  const match = PAGE.match(new RegExp("  function " + name + "\\([\\s\\S]*?\\n  \\}"));
  return match && match[0];
}
async function runCase(name, callback) {
  try {
    await callback();
    passed++;
    console.log("  PASS " + name);
  } catch (error) {
    failed++;
    console.log("  FAIL " + name + ": " + (error && error.stack || error));
  }
}

async function main() {
  if (!SCRIPT) {
    console.log("WREN-CONSENT: 0 passed, 1 failed");
    console.error("The page script markers were not found.");
    process.exitCode = 1;
    return;
  }

  await runCase("page load never calls providers, with or without remembered steps", function () {
    [null, { k: ["policyQuiz"], d: "2026-10-25" }].forEach(function (saved) {
      const env = makeEnv(saved);
      assert.strictEqual(env.counts.fetch, 0);
      assert.strictEqual(env.counts.srConstruct, 0);
      assert.strictEqual(env.counts.speak, 0);
      assert.strictEqual(env.storageWrites.length, 0);
    });
  });

  await runCase("chat consent card discloses sharing and removes the composer until agreement", function () {
    const env = makeEnv();
    env.mode("chat");
    const card = env.chat.innerHTML;
    const text = env.text();
    ["Claude", "Anthropic", "Foundation's server", "earlier messages", "We haven't yet verified how long Anthropic keeps what you send."].forEach(function (phrase) {
      assert.ok(text.includes(phrase), "missing disclosure: " + phrase);
    });
    assert.ok(card.includes('href="/privacy.html"'));
    assert.ok(hasId(card, "ag-consent-yes") && hasId(card, "ag-consent-no"));
    assert.ok(card.indexOf('id="ag-consent-yes"') < card.indexOf('id="ag-consent-no"'));
    assert.ok(card.includes('class="ag-btn ag-btn--solid" id="ag-consent-yes"'));
    assert.ok(card.includes('class="ag-btn ag-btn--solid" id="ag-consent-no"'));
    assert.ok(!hasId(card, "ag-msg") && !hasId(card, "ag-mic"));
    env.keydown("ag-msg", "should not send");
    env.click("ag-send");
    env.click("ag-ask-steps");
    assert.strictEqual(env.counts.fetch, 0);
    assert.strictEqual(env.counts.speak, 0);
  });

  await runCase("Not now stays local and quick questions finish without provider calls", function () {
    const env = makeEnv();
    env.mode("chat");
    env.click("ag-consent-no");
    assert.strictEqual(env.counts.fetch, 0);
    assert.strictEqual(env.document.querySelector("#ag-toast").textContent, "No problem. Quick questions stay in your browser.");
    assert.ok(env.chat.innerHTML.includes('data-mode="steps"'));
    finishQuickQuestions(env);
    assert.ok(env.text().includes("Three next steps"));
    assert.strictEqual(env.counts.fetch, 0);
  });

  await runCase("agree then send preserves the exact Wren chat request and renders the reply", async function () {
    const env = makeEnv();
    approveChat(env);
    const composer = env.chat.innerHTML;
    assert.ok(composer.includes('class="ag-link" id="ag-withdraw">Stop and withdraw</button>'));
    assert.ok(composer.includes('id="ag-restart">Choose another way</button>'));
    assert.ok(composer.indexOf('id="ag-withdraw"') < composer.indexOf('id="ag-restart"'));
    send(env, "What should our group do?");
    assert.strictEqual(env.counts.fetch, 1);
    const request = env.fetchCalls[0];
    assert.strictEqual(request.url, "https://community.aigovops-foundation.com/api/wren/chat");
    assert.strictEqual(request.options.method, "POST");
    assert.deepStrictEqual(Object.keys(request.options.headers), ["Content-Type"]);
    assert.strictEqual(request.options.headers["Content-Type"], "application/json");
    const body = JSON.parse(request.options.body);
    assert.deepStrictEqual(Object.keys(body), ["history", "message"]);
    assert.strictEqual(body.message, "What should our group do?");
    request.resolve({ reply: "A useful first step.", next_steps: [], done: false });
    await flush();
    assert.ok(env.text().includes("A useful first step."));
    assert.strictEqual(env.counts.fetch, 1);
    assert.strictEqual(env.counts.speak, 0);
  });

  await runCase("withdraw aborts a pending request and requires fresh agreement", async function () {
    const env = makeEnv();
    approveChat(env);
    send(env, "Pending message");
    const signal = env.fetchCalls[0].options.signal;
    env.click("ag-withdraw");
    const withdrawnHtml = env.chat.innerHTML;
    assert.strictEqual(signal.aborted, true);
    assert.strictEqual(env.counts.abort, 1);
    assert.strictEqual(env.counts.cancel, 2);
    assert.strictEqual(env.document.querySelector("#ag-toast").textContent, "Stopped. Nothing more will be sent.");
    env.resolve(0, { reply: "late reply must stay hidden", next_steps: [], done: false });
    await flush();
    assert.ok(!env.chat.innerHTML.includes("late reply must stay hidden"));
    assert.strictEqual(env.chat.innerHTML, withdrawnHtml);
    env.click("ag-ask-steps");
    assert.strictEqual(env.counts.fetch, 1);
    env.mode("chat");
    assert.ok(hasId(env.chat.innerHTML, "ag-consent-yes"));
    assert.strictEqual(env.counts.fetch, 1);
  });

  await runCase("talk discloses browser speech and gates microphone callbacks until consent", function () {
    const env = makeEnv();
    env.mode("talk");
    assert.ok(env.text().includes("Google, Apple, or Microsoft"));
    env.click("ag-mic");
    assert.strictEqual(env.counts.srConstruct, 0);
    env.click("ag-consent-yes");
    env.click("ag-mic");
    assert.strictEqual(env.counts.srConstruct, 1);
    assert.strictEqual(env.counts.srStart, 1);
    const old = env.recognitionInstances[0];
    env.click("ag-withdraw");
    assert.strictEqual(env.counts.srAbort, 1);
    assert.strictEqual(env.counts.cancel, 3);
    finalResult(old, "old voice text");
    if (old.onerror) old.onerror({ error: "not-allowed" });
    if (old.onend) old.onend();
    assert.strictEqual(env.counts.fetch, 0);
    assert.strictEqual(env.counts.speak, 0);
    assert.strictEqual(env.document.querySelector("#ag-toast").textContent, "Stopped. Nothing more will be sent.");
  });

  await runCase("restart, mode changes, and pagehide suppress late recognition callbacks", function () {
    const restarted = makeEnv();
    approveTalk(restarted);
    const restartRec = startRecognition(restarted);
    restarted.click("ag-restart");
    finalResult(restartRec, "after restart");
    if (restartRec.onend) restartRec.onend();
    assert.strictEqual(restarted.counts.fetch, 0);

    const switched = makeEnv();
    approveTalk(switched);
    const switchRec = startRecognition(switched);
    switched.mode("chat");
    switched.mode("talk");
    assert.ok(hasId(switched.chat.innerHTML, "ag-consent-yes"));
    finalResult(switchRec, "after mode change");
    if (switchRec.onend) switchRec.onend();
    assert.strictEqual(switched.counts.fetch, 0);

    const hidden = makeEnv();
    approveTalk(hidden);
    const hiddenRec = startRecognition(hidden);
    hidden.pagehide();
    finalResult(hiddenRec, "after pagehide");
    if (hiddenRec.onend) hiddenRec.onend();
    assert.strictEqual(hidden.counts.fetch, 0);
  });

  await runCase("late fetch resolutions after restart, mode change, and pagehide do not render or fall back", async function () {
    for (const end of ["restart", "mode", "pagehide"]) {
      const env = makeEnv();
      approveChat(env);
      send(env, "pending " + end);
      if (end === "restart") env.click("ag-restart");
      else if (end === "mode") env.mode("talk");
      else env.pagehide();
      const endedHtml = env.chat.innerHTML;
      env.resolve(0, { reply: "late " + end, next_steps: [], done: false }, false);
      await flush();
      assert.strictEqual(env.chat.innerHTML, endedHtml);
      assert.ok(!env.text().includes("switch to quick questions"));
      assert.strictEqual(env.counts.speak, 0);
      assert.strictEqual(env.fetchCalls.length, 1);
    }
  });

  await runCase("consented talk sends on recognition end and speaks one reply", async function () {
    const env = makeEnv();
    approveTalk(env);
    const recognition = startRecognition(env);
    finalResult(recognition, "Please suggest next steps");
    if (recognition.onend) recognition.onend();
    assert.strictEqual(env.counts.fetch, 1);
    assert.strictEqual(env.fetchCalls[0].url, "https://community.aigovops-foundation.com/api/wren/chat");
    env.resolve(0, { reply: "Here are three steps.", next_steps: [], done: false });
    await flush();
    assert.ok(env.text().includes("Here are three steps."));
    assert.strictEqual(env.counts.speak, 1);
    assert.strictEqual(env.counts.srStart, 1);
  });

  await runCase("fallback during active talk ends the session and requires fresh consent", async function () {
    const env = makeEnv();
    approveTalk(env);
    const old = startRecognition(env);
    finalResult(old, "Please suggest next steps");
    if (old.onend) old.onend();
    assert.strictEqual(env.counts.fetch, 1);
    env.resolve(0, {}, false);
    await flush();
    assert.ok(env.text().includes("switch to quick questions"));
    assert.ok(env.runTimer(1600));
    assert.ok(env.chat.innerHTML.includes('data-one='));
    assert.ok(!env.chat.innerHTML.includes('id="ag-msg"'));
    assert.strictEqual(env.counts.srAbort, 1);
    assert.strictEqual(env.counts.cancel, 3);
    finalResult(old, "late talk after fallback");
    if (old.onend) old.onend();
    assert.strictEqual(env.counts.fetch, 1);
    env.mode("talk");
    assert.ok(hasId(env.chat.innerHTML, "ag-consent-yes"));
    env.click("ag-mic");
    send(env, "blocked until renewed");
    assert.strictEqual(env.counts.fetch, 1);
    assert.strictEqual(env.counts.srConstruct, 1);
    env.click("ag-consent-yes");
    env.click("ag-mic");
    assert.strictEqual(env.counts.srConstruct, 2);
  });

  await runCase("pagehide and persisted pageshow scrub restored live conversation text", async function () {
    const env = makeEnv();
    approveChat(env);
    send(env, "private visitor phrase");
    env.resolve(0, { reply: "private reply phrase", next_steps: [], done: false });
    await flush();
    const restoredMarkup = env.chat.innerHTML;
    assert.ok(restoredMarkup.includes("private visitor phrase"));
    assert.ok(restoredMarkup.includes("private reply phrase"));
    env.pagehide();
    assert.ok(!env.chat.innerHTML.includes("private visitor phrase"));
    assert.ok(!env.chat.innerHTML.includes("private reply phrase"));
    assert.ok(hasId(env.chat.innerHTML, "ag-consent-yes"));
    assert.ok(!env.chat.innerHTML.includes('id="ag-msg"'));
    env.chat.innerHTML = restoredMarkup;
    env.pageshow(true);
    assert.ok(!env.chat.innerHTML.includes("private visitor phrase"));
    assert.ok(!env.chat.innerHTML.includes("private reply phrase"));
    assert.ok(hasId(env.chat.innerHTML, "ag-consent-yes"));
    assert.ok(!env.chat.innerHTML.includes('id="ag-msg"'));
    send(env, "blocked after restore");
    env.click("ag-send");
    assert.strictEqual(env.counts.fetch, 1);
    env.click("ag-consent-yes");
    send(env, "new conversation after restore");
    assert.strictEqual(env.counts.fetch, 2);
    const history = JSON.parse(env.fetchCalls[1].options.body).history;
    assert.deepStrictEqual(history, [{ role: "wren", text: GREETING }]);
  });

  await runCase("static permission, storage, wire, and protected-flow contracts hold", function () {
    assert.ok(/var WREN_CONSENT_VERSION = "web-wren-2026-11-1";/.test(PAGE));
    assert.ok(/function hasConsent\(\)[\s\S]*?WREN_CONSENT_VERSION[\s\S]*?live\.consent\.mode === mode[\s\S]*?live\.consent\.gen === live\.gen[\s\S]*?isLive\(\)/.test(PAGE));
    assert.ok(!/(?:localStorage|sessionStorage)\.(?:setItem|removeItem)\s*\([^)]*consent/i.test(PAGE));
    assert.ok(PAGE.includes('body: JSON.stringify({ history: prior, message: text })'));
    const currentRequest = PAGE.match(/fetch\(API \+ "\/chat", \{ method:"POST", headers:\{ "Content-Type":"application\/json" \}, signal: ctrl \? ctrl\.signal : undefined,\s*body: JSON\.stringify\(\{ history: prior, message: text \}\) \}\)/);
    assertUnchanged("request", currentRequest && currentRequest[0]);
    ["callForm", "callBody", "wireCall", "uploadForm", "startRec", "stopRec", "sendUpload", "deleteMemo"].forEach(function (name) {
      assertUnchanged(name, pageFunctions(name));
    });
    const callButton = /<button type="button" class="ag-way" data-mode="call"[^>]*>[\s\S]*?<\/button>/;
    assertUnchanged("callButton", PAGE.match(callButton)[0]);
    const donation = /<a href="https:\/\/buy\.stripe\.com[^"]+"[^>]*>support the Foundation[^<]*<\/a>/;
    assertUnchanged("donation", PAGE.match(donation)[0]);
    assert.ok(PAGE.includes('id="ag-cok"'));
    assert.ok(/var WREN_CONSENT_VERSION = "web-wren-2026-11-1"/.test(PAGE));
    assert.ok(PAGE.includes("Chat and Talk ask for your agreement first and can be stopped at any time."));
  });

  console.log("WREN-CONSENT: " + passed + " passed, " + failed + " failed");
  if (failed) process.exitCode = 1;
}

main().catch(function (error) {
  console.error(error && error.stack || error);
  console.log("WREN-CONSENT: " + passed + " passed, 1 failed");
  process.exitCode = 1;
});
