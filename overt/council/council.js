"use strict";

const get = id => document.getElementById(id);
const known = value => value == null || value === "" ? "unknown" : value;
const asText = value => Array.isArray(value) ? value.map(asText).join("; ")
  : typeof value === "object" && value !== null ? Object.entries(value).map(([key, val]) => key + ": " + asText(val)).join(" · ")
    : String(known(value));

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

function showDecision(item) {
  const id = "decision-" + item.id;
  const row = add(get("decision-rows"), "tr");
  const question = add(row, "th");
  question.scope = "row";
  const link = add(question, "a", item.id + " · " + item.question);
  link.href = "#" + id;
  for (const field of ["asked_by", "addressed_to", "date", "time", "language"]) {
    add(row, "td", known(item[field]));
  }
  verdict(add(row, "td"), item.recommendation);
  const votes = Object.entries(item.seat_positions || {}).map(([seat, position]) => seat + ": " + asText(position));
  add(row, "td", votes.length ? votes.join("; ") : "No votes recorded");

  const article = add(get("decisions"), "article");
  article.id = id;
  add(article, "h3", item.id + " · " + item.question);
  verdict(add(article, "p"), item.recommendation);
  add(article, "p", item.rationale);
  const details = add(article, "details");
  add(details, "summary", "Proposed changes, tests and sources for " + item.id);
  for (const [label, field] of [["Source", "source"], ["Clauses", "clauses"], ["Example", "example"], ["Proposed clause text", "proposed_clause_text"]]) {
    add(details, "h4", label);
    const paragraph = add(details, "p", item[field]);
    if (field === "proposed_clause_text") paragraph.className = "clause-text";
  }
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
  link.addEventListener("click", () => { details.open = true; });
}

function showCouncilRecord(council) {
  const record = get("council-record");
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
