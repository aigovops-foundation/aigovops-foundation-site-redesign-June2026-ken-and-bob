#!/usr/bin/env python3
"""Validate the dashboard snapshot, receipts and browser render.

Set PLAYWRIGHT_MODULE to an installed Playwright module and OVERT_RC1_ROOT to
the checksum-verified RC1 companion to also check its legacy envelope verifier.
"""

import copy
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
from shutil import copyfile
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from datetime import date

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

import overt_council_receipts as receipts

ROOT = receipts.DATA.parent
DATA = receipts.read_json(receipts.DATA / "overt-council.json")
ITEMS = receipts.items_for(DATA)
LEDGER = receipts.read_json(receipts.DATA / "overt-council-receipts.json")
TRUST = receipts.read_json(receipts.TRUST)
PUBLIC = serialization.load_pem_public_key(receipts.PUBLIC.read_bytes())
EVIDENCE = receipts.read_json(receipts.DATA / "overt-council-evidence.json")
MUST_FAIL = receipts.read_json(receipts.DATA / "overt-council-must-fail.json")
HISTORY = receipts.read_json(receipts.HISTORY)

BROWSER = r"""
const assert = require("node:assert/strict");
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || "playwright");
(async () => {
  const url = process.argv[1];
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
    const errors = [];
    const external = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.route("**/*", async route => {
      if (new URL(route.request().url()).origin !== new URL(url).origin) {
        external.push(route.request().url());
        await route.abort();
      } else {
        await route.continue();
      }
    });
    await page.goto(url);
    await page.locator("#ledger details").first().waitFor({state: "attached"});
    const content = await page.evaluate(async () => {
      const data = await (await fetch("../../data/overt-council.json")).json();
      const items = Array.isArray(data) ? data : data.items;
      return items;
    });
    assert.equal(await page.locator("#decisions article").count(), content.length);
    assert.equal(await page.locator("#ledger").isVisible(), false);
    await page.getByText("Change-receipt ledger", {exact: true}).press("Enter");
    assert.equal(await page.locator("#ledger").isVisible(), true);
    assert.equal(await page.locator("#ledger summary").filter({hasText: "Historical draft"}).count(), 6);
    assert.equal(await page.locator("#ledger summary").filter({hasText: "Council final"}).count(), content.length);
    assert.ok((await page.locator("#review-status").innerText()).includes("council final, 6 seats, 15 Dec 2026"));
    assert.ok(await page.locator("#decision-Q0 summary").filter({hasText: "not reproduced by secretary"}).count());
    assert.ok(await page.locator("#decision-Q0 summary").filter({hasText: "no exit code"}).count());
    assert.equal(await page.locator("#evidence article").count(), 5);
    const q0 = page.locator("#issue-282");
    const q0Results = q0.getByRole("link", {name: "Expected and actual results"});
    assert.equal(await q0Results.isVisible(), false);
    await q0.getByText("Q0 follow-up: response to issue #282", {exact: true}).press("Enter");
    assert.equal(await q0Results.isVisible(), true);
    const q0Report = await page.evaluate(async href => (await fetch(href)).json(), await q0Results.getAttribute("href"));
    const q0Text = await q0.innerText();
    for (const value of ["Unknown", "Contradicted", q0Report.summary, "exit " + q0Report.exit_code, "Conformance: " + q0Report.conformance]) {
      assert.ok(q0Text.includes(value));
    }
    assert.equal(await q0.getByRole("link", {name: "Discuss on GitHub issue #282"}).getAttribute("href"),
      "https://github.com/aigovops-foundation/aigovops-foundation-site-redesign-June2026-ken-and-bob/issues/282");
    const report = await page.evaluate(async () => (await fetch("../../data/overt-council-must-fail.json")).json());
    const mustFail = page.locator("#must-fail");
    assert.equal(await mustFail.isVisible(), false);
    await page.getByText("Must-fail test results", {exact: true}).press("Enter");
    assert.equal(await mustFail.isVisible(), true);
    assert.ok((await mustFail.innerText()).includes("Conformance: unassessed."));
    assert.equal(await mustFail.locator("details").count(), report.results.length);
    for (const run of report.results) {
      const summary = mustFail.getByText(run.decision + " · " + run.id + " · " + run.title, {exact: false});
      const text = await summary.innerText();
      assert.ok(text.endsWith(run.status === "not-executable" ? "Not executable" : run.status === "passed" ? "Passed" : "Failed"));
      await summary.press("Enter");
      assert.ok((await summary.locator("..").innerText()).includes(run.output));
    }
    assert.equal(await page.locator("meta[name=robots]").getAttribute("content"), "noindex, nofollow");
    async function checkComment(link, title) {
      const href = await link.getAttribute("href");
      assert.ok(href.includes("title=%5BOVERT+RC2") && href.includes("%0A"));
      const url = new URL(href);
      assert.equal(url.origin + url.pathname, "https://github.com/aigovops-foundation/aigovops-foundation-site-redesign-June2026-ken-and-bob/issues/new");
      assert.equal(url.searchParams.get("title"), title);
      assert.equal(url.searchParams.get("labels"), "overt-council");
      assert.equal(url.searchParams.get("body"), "Your position: keep/change/defer\n\nWhy:\n\nExample:\n");
    }
    await checkComment(page.getByRole("link", {name: "Comment on the whole review"}), "[OVERT RC2] Whole review");
    const normal = text => text.replace(/\s+/g, " ").trim();
    for (const item of content) {
      const article = page.locator("#decision-" + item.id);
      const heading = await article.locator("h3").innerText();
      assert.ok(heading.startsWith(item.id + " · "));
      await checkComment(article.getByRole("link", {name: "Comment on this decision (" + item.id + ")"}), "[OVERT RC2 " + item.id + "] " + heading.split(" · ")[1]);
      assert.equal(await article.locator(".verdict").getAttribute("data-verdict"), item.recommendation);
      assert.match(await article.locator(".council-meta").innerText(), /Asked by: .+ · For: .+ · Date: .+ · Time: .+ · Language: .+/);
      const details = article.locator(":scope > details");
      assert.equal(await details.locator("h4").first().isVisible(), false);
      await details.locator(":scope > summary").press("Enter");
      const full = normal(await details.textContent());
      for (const field of [item.question, item.rationale, item.example, item.proposed_clause_text, ...item.sources]) {
        assert.ok(full.includes(normal(field)), item.id + " is missing original decision detail");
      }
      for (const [seat, position] of Object.entries(item.seat_positions)) {
        assert.ok(full.includes(seat + ": " + position));
      }
      for (const record of [...item.code_changes, ...item.tests, ...item.test_results]) {
        for (const [key, value] of Object.entries(record)) {
          assert.ok(full.includes(key === "exit_code" ? (value == null ? "no exit code" : "exit " + value) : normal(value)));
        }
      }
    }
    assert.deepEqual(external, []);
    const outside = await page.locator("[src], [href]:not(#review-comment):not(#decisions article > p > a):not(#issue-282-discussion)").evaluateAll(nodes =>
      nodes.map(n => n.getAttribute("src") || n.getAttribute("href")).filter(value => /^(?:[a-z]+:|\/\/)/i.test(value)));
    assert.deepEqual(outside, []);
    assert.deepEqual(errors, []);
    await page.setViewportSize({width: 390, height: 844});
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 390);
    await page.locator("details[open]").evaluateAll(nodes => nodes.forEach(node => { node.open = false; }));
    if (process.env.OVERT_SCREENSHOT) {
      await page.setViewportSize({width: 1280, height: 1000});
      await page.evaluate(() => { window.scrollTo(0, 0); });
      await page.screenshot({path: process.env.OVERT_SCREENSHOT});
    }
    if (process.env.OVERT_MOBILE_SCREENSHOT) {
      await page.setViewportSize({width: 390, height: 844});
      await page.locator("#decision-Q0").evaluate(node => node.scrollIntoView());
      await page.screenshot({path: process.env.OVERT_MOBILE_SCREENSHOT});
    }
    console.log(content.length + " cards and 7 issue drafts verified; issue #282 results, full details, evidence, receipts, keyboard interaction, mobile width and no external requests verified.");
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
"""


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, _format, *_args):
        pass


class CouncilTest(unittest.TestCase):
    def test_q0_issue_282_results_match_synthetic_run(self):
        captured = receipts.read_json(receipts.DATA / "overt-council-q0-issue-282.json")
        run = subprocess.run([sys.executable, "scripts/test-overt-q0.py"], cwd=ROOT,
                             check=True, capture_output=True, text=True)
        self.assertEqual(captured, json.loads(run.stdout))
        self.assertEqual(captured["conformance"], "unassessed")
        self.assertEqual(captured["exit_code"], 0)

    def test_must_fail_results_distinguish_rc2_vectors_and_related_checks(self):
        self.assertEqual(MUST_FAIL["conformance"], "unassessed")
        rows = {row["id"]: row for row in MUST_FAIL["results"]}
        self.assertEqual(len(rows), len(MUST_FAIL["results"]))
        expected = {"MF-004", "MF-005", "MF-006", "MF-007", "MF-008", "Q2-reset-replay", "Q2-custody"}
        self.assertEqual({key for key, row in rows.items() if row["status"] == "not-executable"}, expected)
        for key in expected:
            self.assertIsNone(rows[key]["exit_code"])
            self.assertIsNone(rows[key]["tool"])
            self.assertTrue(rows[key]["output"])
        related = {"RC1-unpinned-producer", "RC1-local-only", "Foundry-late-coverage", "Foundry-reserved-bit"}
        self.assertEqual(set(rows) - expected, related)
        for key in related:
            self.assertIn(rows[key]["status"], {"passed", "failed"})
            self.assertTrue(rows[key]["tool"])

    def test_data_schema(self):
        self.assertEqual({item["id"] for item in ITEMS}, {"Q0", "Q1", "Q2", "Q3", "P1", "P2"})
        self.assertEqual(len(set(DATA["council"]["seats"])), 6)
        for item in ITEMS:
            with self.subTest(item=item["id"]):
                for field in ("question", "asked_by", "source", "rationale", "language", "example", "proposed_clause_text"):
                    self.assertIsInstance(item[field], str)
                    self.assertTrue(item[field].strip())
                self.assertTrue(item["addressed_to"])
                date.fromisoformat(item["date"])
                self.assertTrue(item["time"] is None or isinstance(item["time"], str))
                self.assertRegex(item["language"], r"^[a-z]{2,3}(-[A-Za-z0-9]+)*$")
                self.assertIn(item["recommendation"], {"keep", "change", "defer"})
                self.assertIsInstance(item["seat_positions"], dict)
                self.assertEqual(set(item["seat_positions"]), set(DATA["council"]["seats"]))
                self.assertLessEqual(set(item["seat_positions"].values()), {"keep", "change", "defer"})
                self.assertIn("dissent", item)
                for field in ("clauses", "sources", "code_changes", "tests", "test_results"):
                    self.assertIsInstance(item[field], list)
                for change in item["code_changes"]:
                    self.assertEqual(set(change), {"repo", "file", "function", "change", "impact"})
                for test in item["tests"]:
                    self.assertEqual(set(test), {"name", "command", "expect_before", "expect_after"})
        for result in [r for i in ITEMS for r in i["test_results"]] + [r for run in EVIDENCE for r in run["results"]]:
            self.assertEqual(set(result), {"command", "exit_code", "output_excerpt", "source"})
            self.assertIn(type(result["exit_code"]), (int, type(None)))

    def test_committed_receipts_verify(self):
        self.assertEqual(TRUST, receipts.demo_trust(PUBLIC))
        receipts.verify_receipts(DATA, LEDGER, PUBLIC, HISTORY)

    def test_missing_history_does_not_replace_ledger(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            ledger = root / "ledger.json"
            private = root / "private.pem"
            original = receipts.DATA.joinpath("overt-council-receipts.json").read_bytes()
            ledger.write_bytes(original)
            result = self.generate_in(root, private, root / "public.pem", root / "absent.json")
            self.assertEqual(result.returncode, 1)
            self.assertIn("history snapshot missing:", result.stderr)
            self.assertEqual(ledger.read_bytes(), original)
            self.assertFalse(private.exists())

    def test_key_path_alias_is_rejected_before_writing(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            private = root / "private.pem"
            public = root / "public.pem"
            public.symlink_to(private.name)
            result = self.generate_in(root, private, Path(public.name), root / "absent.json", "--new-chain")
            self.assertEqual(result.returncode, 1)
            self.assertIn("public and private key paths must be different", result.stderr)
            self.assertEqual(set(root.iterdir()), {public})

    def test_explicit_new_chain_can_be_generated_and_verified(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            private = root / "private.pem"
            public = root / "public.pem"
            result = self.generate_in(root, private, public, root / "absent.json", "--new-chain")
            self.assertEqual(result.returncode, 0, result.stderr)
            ledger = root / "ledger.json"
            original = ledger.read_bytes()
            key = serialization.load_pem_public_key(public.read_bytes())
            receipts.verify_receipts(DATA, receipts.read_json(ledger), key)
            self.assertEqual(receipts.read_json(root / "trust.json"), receipts.demo_trust(key))
            result = self.generate_in(root, private, public, root / "absent.json", "--new-chain")
            self.assertEqual(result.returncode, 1)
            self.assertIn("--new-chain requires an unused receipt ledger path", result.stderr)
            self.assertEqual(ledger.read_bytes(), original)

    def test_new_chain_cannot_replace_historical_pins(self):
        for use_alias in (False, True):
            with self.subTest(use_alias=use_alias), TemporaryDirectory() as directory:
                root = Path(directory)
                checkout = root / "checkout"
                script = checkout / "scripts" / "overt_council_receipts.py"
                script.parent.mkdir(parents=True)
                copyfile(receipts.__file__, script)
                data = checkout / "data"
                data.mkdir()
                snapshot = data / "overt-council.json"
                copyfile(receipts.DATA / snapshot.name, snapshot)
                public = data / receipts.PUBLIC.name
                trust = data / receipts.TRUST.name
                copyfile(receipts.PUBLIC, public)
                copyfile(receipts.TRUST, trust)
                original = {path: path.read_bytes() for path in (snapshot, public, trust)}
                private, ledger = root / "private.pem", root / "standalone.json"
                public_alias = root / "public.pem"
                os.link(public, public_alias)
                flags = ["--public-key", str(public_alias), "--trust", str(root / "fresh-trust.json")] if use_alias else []
                result = subprocess.run([
                    sys.executable, str(script), "--new-chain", "--receipts", str(ledger),
                    *flags, "generate", "--private-key", str(private), "--author", "Test signer",
                ], text=True, capture_output=True, check=False)
                self.assertEqual(result.returncode, 1)
                self.assertIn("historical", result.stderr)
                self.assertEqual({path: path.read_bytes() for path in original}, original)
                self.assertFalse(private.exists())
                self.assertFalse(ledger.exists())

    def test_generation_refuses_output_aliases_before_writing(self):
        for output, target, alias in (
            ("receipts", "public-key", "direct"),
            ("trust", "private-key", "symlink"),
            ("public-key", "data", "hardlink"),
            ("trust", "history-data", "direct"),
        ):
            with self.subTest(output=output, target=target, alias=alias), TemporaryDirectory() as directory:
                root = Path(directory)
                paths = {name: root / name for name in ("data", "history-data", "receipts", "public-key", "trust", "private-key")}
                for name, source in (("data", receipts.DATA / "overt-council.json"), ("history-data", receipts.HISTORY)):
                    copyfile(source, paths[name])
                if alias == "direct":
                    paths[output] = paths[target]
                elif alias == "symlink":
                    paths[output].symlink_to(paths[target].name)
                else:
                    os.link(paths[target], paths[output])
                before = {path.name: path.read_bytes() if path.exists() else None for path in root.iterdir()}
                result = subprocess.run([
                    sys.executable, receipts.__file__, "--new-chain",
                    *(part for name, path in paths.items() if name != "private-key" for part in ("--" + name, str(path))),
                    "generate", "--private-key", str(paths["private-key"]), "--author", "Test signer",
                ], text=True, capture_output=True, check=False)
                self.assertEqual(result.returncode, 1)
                self.assertIn(f"--{output}", result.stderr)
                self.assertIn(f"--{target}", result.stderr)
                self.assertEqual({path.name: path.read_bytes() if path.exists() else None for path in root.iterdir()}, before)

    def generate_in(self, root, private, public, history, *flags):
        return subprocess.run([
            sys.executable, str(ROOT / "scripts" / "overt_council_receipts.py"),
            "--history-data", str(history), "--receipts", str(root / "ledger.json"),
            "--public-key", str(public), "--trust", str(root / "trust.json"),
            *flags, "generate", "--private-key", str(private), "--author", "Test signer",
        ], cwd=root, text=True, capture_output=True, check=False)

    def test_tampered_item(self):
        data = copy.deepcopy(DATA)
        data["items"][0]["rationale"] += " amended"
        with self.assertRaisesRegex(ValueError, "does not bind the expected item"):
            receipts.verify_receipts(data, LEDGER, PUBLIC, HISTORY)

    def test_tampered_council_metadata(self):
        data = copy.deepcopy(DATA)
        data["council"]["secretary_verification_note"] += " amended"
        with self.assertRaisesRegex(ValueError, "does not bind the expected item"):
            receipts.verify_receipts(data, LEDGER, PUBLIC, HISTORY)

    def test_broken_chain(self):
        bad = copy.deepcopy(LEDGER)
        bad[len(HISTORY["items"])]["payload"]["previous_envelope_sha256"] = None
        with self.assertRaisesRegex(ValueError, "broken envelope chain"):
            receipts.verify_receipts(DATA, bad, PUBLIC, HISTORY)

    def test_wrong_key(self):
        with self.assertRaisesRegex(ValueError, "invalid producer signature"):
            receipts.verify_receipts(DATA, LEDGER, Ed25519PrivateKey.generate().public_key(), HISTORY)

    def test_missing_signature(self):
        bad = copy.deepcopy(LEDGER)
        del bad[0]["producer"]["signature"]
        with self.assertRaisesRegex(ValueError, "missing or unexpected producer signature"):
            receipts.verify_receipts(DATA, bad, PUBLIC, HISTORY)

    def test_canonical_subset(self):
        self.assertEqual(receipts.canonical({"\ue000": 0, "\U00010000": 1}).decode(), '{"\U00010000":1,"\ue000":0}')
        with self.assertRaises(ValueError):
            receipts.canonical({"float": 1.0})
        with self.assertRaises(ValueError):
            receipts.canonical({"large": 2**53})

    @unittest.skipUnless(os.environ.get("OVERT_RC1_ROOT"), "set OVERT_RC1_ROOT to verify against the RC1 companion")
    def test_rc1_legacy_envelope(self):
        sys.path.insert(0, os.environ["OVERT_RC1_ROOT"])
        try:
            from overt_as_code.envelope import canonical, verify
            for item, envelope in zip(HISTORY["items"] + ITEMS, LEDGER):
                self.assertEqual(canonical(item), receipts.canonical(item))
                self.assertEqual(verify(envelope, TRUST), {
                    "sha256": envelope["sha256"], "producer": "verified",
                    "notary": "absent", "inclusion": "absent",
                })
        finally:
            sys.path.pop(0)

    def test_page_renders_every_item_without_external_urls(self):
        handler = partial(QuietHandler, directory=ROOT)
        with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                subprocess.run(
                    ["node", "-e", BROWSER, f"http://127.0.0.1:{server.server_port}/overt/council/"],
                    check=True, timeout=45,
                )
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    unittest.main(verbosity=2)
