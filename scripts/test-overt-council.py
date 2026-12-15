#!/usr/bin/env python3
"""Validate the dashboard snapshot, receipts and browser render.

Set PLAYWRIGHT_MODULE to an installed Playwright module and OVERT_RC1_ROOT to
the checksum-verified RC1 companion to also check its legacy envelope verifier.
"""

import copy
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
import subprocess
import sys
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
    await page.locator("#ledger details").first().waitFor({state: "visible"});
    const content = await page.evaluate(async () => {
      const data = await (await fetch("../../data/overt-council.json")).json();
      const items = Array.isArray(data) ? data : data.items;
      return items.map(({id, question}) => ({id, question}));
    });
    assert.equal(await page.locator("#decision-rows tr").count(), content.length);
    assert.equal(await page.locator("#decisions article").count(), content.length);
    assert.equal(await page.locator("#ledger summary").filter({hasText: "Historical draft"}).count(), 6);
    assert.equal(await page.locator("#ledger summary").filter({hasText: "Council final"}).count(), content.length);
    assert.ok((await page.locator("#review-status").innerText()).includes("council final, 6 seats, 15 Dec 2026"));
    assert.equal(await page.locator("#decision-rows td").filter({hasText: "overt-editor:"}).count(), content.length);
    assert.ok(await page.locator("#decision-Q0 summary").filter({hasText: "not reproduced by secretary"}).count());
    assert.ok(await page.locator("#decision-Q0 summary").filter({hasText: "no exit code"}).count());
    assert.equal(await page.locator("#evidence article").count(), 5);
    assert.equal(await page.locator("meta[name=robots]").getAttribute("content"), "noindex, nofollow");
    for (const {id, question} of content) {
      const link = page.locator('#decision-rows a[href="#decision-' + id + '"]');
      assert.ok((await link.innerText()).includes(question));
      await link.press("Enter");
      const article = page.locator("#decision-" + id);
      assert.ok((await article.locator("h3").innerText()).includes(question));
      assert.equal(await article.locator("details").first().getAttribute("open"), "");
    }
    const outside = await page.locator("[src], [href]").evaluateAll(nodes =>
      nodes.map(n => n.getAttribute("src") || n.getAttribute("href")).filter(value => /^(?:[a-z]+:|\/\/)/i.test(value)));
    assert.deepEqual(outside, []);
    assert.deepEqual(external, []);
    assert.deepEqual(errors, []);
    if (process.env.OVERT_SCREENSHOT) {
      await page.evaluate(() => { window.scrollTo(0, 0); });
      await page.screenshot({path: process.env.OVERT_SCREENSHOT});
    }
    await page.setViewportSize({width: 390, height: 844});
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 390);
    console.log(content.length + " decisions, evidence and receipts rendered; keyboard detail links, mobile width and no external requests verified.");
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
"""


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, _format, *_args):
        pass


class CouncilTest(unittest.TestCase):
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
