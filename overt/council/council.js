"use strict";

const get = id => document.getElementById(id);
const known = value => value == null || value === "" ? "unknown" : value;
const asText = value => Array.isArray(value) ? value.map(asText).join("; ")
  : typeof value === "object" && value !== null ? Object.entries(value).map(([key, val]) => key + ": " + asText(val)).join(" · ")
    : String(known(value));

const summaries = {
  Q0: [
    "How can a hospital tell if a blocked file got through on retry?",
    "A signed denial shows what the gateway reported, not what reached the archive.",
    "The gateway denies a test file, but the archive independently confirms receiving it on retry: the file was not prevented from getting through.",
  ],
  Q1: [
    "What should teams keep in the one-page starter test?",
    "Keep the claim, the signature check and the retry check; save deeper checks for teams that make those claims.",
    "A team tries one allowed export and one denied export with a retry; if the archive was offline, whether the file was kept out is unknown.",
  ],
  Q2: [
    "Should Level 4 still require independent custody?",
    "An operator disclosing who controls the measurement system is not the same as someone independent controlling it.",
    "A fresh response that still shows the old measurement after a configuration change does not qualify the path for Level 4.",
  ],
  Q3: [
    "How should sites report outages and late receipts?",
    "Keep the current disclosure rules so later uploads cannot erase gaps, and review offline receipt issuance separately.",
    "An outage declared ten minutes after it starts still counts as an outage; receipts rebuilt later do not count as timely evidence.",
  ],
  P1: [
    "What should One Receipt say about a hardware claim it did not verify?",
    "A receipt can tell you what its issuer claimed without proving the hardware report or the code that ran.",
    "An unsigned OR-0 receipt gets a declaration-only warning and stays at OR-0.",
  ],
  P2: [
    "How should Policy Foundry report coverage when the expected count is missing?",
    "Counting submitted receipts alone cannot tell you how many actions needed evidence.",
    "No inventory means unknown, a verified empty period has no rate, and zero timely receipts out of three expected is 0%.",
  ],
};

function commentUrl(id, question) {
  const url = new URL("https://github.com/aigovops-foundation/aigovops-foundation-site-redesign-June2026-ken-and-bob/issues/new");
  url.search = new URLSearchParams({
    title: id ? "[OVERT RC2 " + id + "] " + question : "[OVERT RC2] Whole review",
    body: "Your position: keep/change/defer\n\nWhy:\n\nExample:\n",
    labels: "overt-council",
  });
  return url.href;
}

function add(parent, tag, text) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = asText(text);
  parent.append(element);
  return element;
}

function list(parent, values, empty) {
  if (!values.length) {
    add(parent, "p", empty);
    return;
  }
  const ul = add(parent, "ul");
  for (const value of values) add(ul, "li", value);
}

function verdict(parent, value) {
  const badge = add(parent, "span", value);
  badge.className = "verdict";
  badge.dataset.verdict = value;
}

function showResults(parent, results) {
  if (!results.length) add(parent, "p", "No captured result for this item.");
  for (const result of results) {
    const box = add(parent, "details");
    add(box, "summary", result.source + " · " + (result.exit_code == null ? "no exit code" : "exit " + result.exit_code));
    add(box, "pre", result.command);
    add(box, "pre", result.output_excerpt);
  }
}

function showMustFail(report) {
  const panel = get("must-fail");
  add(panel, "p", "Conformance: " + report.conformance + ".");
  const proposed = add(panel, "div");
  const related = add(panel, "div");
  add(proposed, "h3", "Proposed RC2 vectors");
  add(related, "h3", "Related checks actually run");
  for (const run of report.results) {
    const box = add(run.tool ? related : proposed, "details");
    const status = {"passed": "Passed", "failed": "Failed", "not-executable": "Not executable"}[run.status];
    add(box, "summary", run.decision + " · " + run.id + " · " + run.title + " — " + status);
    add(box, "p", "Expected: " + run.expected);
    if (run.tool) add(box, "p", run.tool + (run.exit_code == null ? "" : " · exit " + run.exit_code));
    add(box, "p", run.output);
  }
}

function showDecision(item) {
  const [question, why, example] = summaries[item.id] || [item.question, item.rationale, item.example];
  const votes = Object.entries(item.seat_positions || {}).map(([seat, position]) => seat + ": " + asText(position));
  const tally = ["keep", "change", "defer"].map(position => [
    position, Object.values(item.seat_positions || {}).filter(value => value === position).length,
  ]).filter(([, count]) => count).sort((a, b) => b[1] - a[1]);
  const article = add(get("decisions"), "article");
  article.id = "decision-" + item.id;
  add(article, "h3", item.id + " · " + question);
  const answer = add(article, "p");
  verdict(answer, item.recommendation);
  add(answer, "span", "Final vote: " + (tally.map(([position, count]) => count + " " + position).join(", ") || "not recorded")).className = "council-vote";
  add(add(article, "p"), "strong", "Why: ").after(why);
  add(add(article, "p"), "strong", "Example: ").after(example);
  add(article, "p", "Asked by: " + asText(item.asked_by) + " · For: " + asText(item.addressed_to) +
    " · Date: " + asText(item.date) + " · Time: " + asText(item.time) + " · Language: " + asText(item.language)).className = "council-meta";
  const link = add(add(article, "p"), "a", "Comment on this decision");
  link.href = commentUrl(item.id, question);
  link.setAttribute("aria-label", "Comment on this decision (" + item.id + ")");
  const details = add(article, "details");
  add(details, "summary", "Full decision and evidence for " + item.id);
  for (const [label, field] of [["Original question", "question"], ["Source", "source"], ["Council rationale", "rationale"], ["Full example", "example"], ["Clauses", "clauses"], ["Proposed clause text", "proposed_clause_text"]]) {
    add(details, "h4", label);
    const paragraph = add(details, "p", item[field]);
    if (field === "proposed_clause_text") paragraph.className = "clause-text";
  }
  add(details, "h4", "Seat votes");
  list(details, votes, "No votes recorded.");
  add(details, "h4", "Code changes and impact");
  list(details, item.code_changes.map(change => change.repo + " · " + change.file + " · " + change.function + ": " + change.change + " Impact: " + change.impact), "No code changes proposed.");
  add(details, "h4", "Proposed tests");
  for (const test of item.tests) {
    add(details, "p", test.name);
    add(details, "pre", test.command);
    add(details, "p", "Before: " + test.expect_before + " After: " + test.expect_after);
  }
  if (!item.tests.length) add(details, "p", "No tests proposed.");
  add(details, "h4", "Actual results");
  showResults(details, item.test_results);
  add(details, "h4", "Dissent");
  add(details, "p", item.dissent == null || item.dissent === "" || (Array.isArray(item.dissent) && !item.dissent.length) ? "None recorded." : item.dissent);
  add(details, "h4", "Sources");
  list(details, item.sources, "No supporting sources recorded.");
}

function showCouncilRecord(council) {
  const record = get("council-record");
  const fields = add(record, "dl");
  for (const [label, key] of [
    ["Council", "name"], ["Organization", "organization"], ["Standard", "standard"],
    ["Date", "date"], ["Language", "language"], ["Seats", "seats"], ["Receipt wording", "phrasing_rule"],
  ]) {
    add(fields, "dt", label);
    add(fields, "dd", council[key]);
  }
  add(record, "p", council.secretary_verification_note);
  add(record, "h3", "Additional amendments");
  for (const amendment of council.additional_amendments) {
    add(record, "p", amendment.clause + " · " + amendment.item + " · " + amendment.recommendation + ": " + amendment.text);
  }
  add(record, "h3", "Assent to the disposition (separate from seat votes)");
  list(record, Object.entries(council.seat_assent_to_disposition).map(([seat, positions]) => seat + ": " + asText(positions)), "No assent recorded.");
}

async function load(name) {
  const response = await fetch("../../data/" + name, { redirect: "error" });
  if (!response.ok) throw new Error("Could not load " + name);
  return response.json();
}

async function init() {
  get("review-comment").href = commentUrl();
  const data = await load("overt-council.json");
  const items = Array.isArray(data) ? data : data.items;
  get("review-status").textContent = (data.status || "Council review") + " · " + items.length + " items";
  items.forEach(showDecision);
  if (data.council) showCouncilRecord(data.council);
  if (location.hash) {
    const target = get(location.hash.slice(1));
    if (target && target.matches("article")) {
      target.querySelector("details").open = true;
      target.scrollIntoView();
    }
  }
  const evidence = await load("overt-council-evidence.json");
  for (const run of evidence) {
    const section = add(get("evidence"), "article");
    add(section, "h3", run.title);
    add(section, "p", run.context);
    showResults(section, run.results);
  }
  showMustFail(await load("overt-council-must-fail.json"));
  const receipts = await load("overt-council-receipts.json");
  const historical = receipts.filter(receipt => !receipt.payload.snapshot_sha256).length;
  add(get("ledger"), "p", receipts.length + " signed demo envelopes: " + historical + " historical draft, " + (receipts.length - historical) + " council final.");
  for (const { payload, sha256, producer } of receipts) {
    const entry = add(get("ledger"), "details");
    entry.className = "ledger-entry";
    const stage = payload.snapshot_sha256 ? "Council final" : "Historical draft";
    add(entry, "summary", stage + " · " + payload.item_id + " · " + payload.author + " · " + payload.timestamp);
    const fields = add(entry, "dl");
    for (const [label, value] of [
      ["Producer key ID", producer.key_id], ["Item SHA-256", payload.item_sha256],
      ["Previous envelope SHA-256", payload.previous_envelope_sha256], ["Payload SHA-256", sha256],
      ...(payload.snapshot_sha256 ? [["Final snapshot SHA-256", payload.snapshot_sha256]] : []),
    ]) {
      add(fields, "dt", label);
      add(add(fields, "dd"), "code", value === null ? "None (first receipt)" : value);
    }
  }
}

init().catch(() => {
  get("review-status").textContent = "Could not load the complete review snapshot.";
});
