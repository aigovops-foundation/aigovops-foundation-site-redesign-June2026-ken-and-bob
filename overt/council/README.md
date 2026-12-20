# OVERT RC2 council snapshot

This is the council final, not an adoption or release vote. It is available on the public review branch, but not linked from the site's navigation. The page is marked `noindex`; that is not access control. Use a local HTTP server from the checkout root (e.g. `python3 -m http.server --bind 127.0.0.1`) and open `/overt/council/`. The page makes no external requests on load. Comment links open public GitHub issue drafts without submitting them.

The complete final snapshot is `data/overt-council.json`, with a readable copy in `council-final.md`. The independent reproduction excerpts live in `data/overt-council-evidence.json`, outside the council vote data. The original six draft envelopes are preserved and verified against `data/overt-council-pre-council.json`. The six final envelopes follow them and bind the whole final JSON snapshot as well as each item. Regeneration uses the original demo key, preserves the draft prefix, and replaces the final suffix. The author is self-declared, not a third-party identity attestation.

## Demo receipts

The tool requires Python 3.11+ and `cryptography==51.0.0` (the version used by the public RC1 companion). From the checkout root:

```sh
python3 scripts/overt_council_receipts.py generate --private-key /path/outside/checkout/demo-key.pem --author "Review author"
python3 scripts/overt_council_receipts.py verify
```

Keep the private key outside the checkout. Only the demo public key and its RC1-format trust pin are tracked. For a separate verification, pass `--public-key` and `--trust` before `verify`; obtain the expected key from an independently authenticated channel before making identity claims.

Generation and verification require the historical snapshot by default. For standalone generation, pass `--new-chain` before the subcommand and supply unused paths for `--receipts`, `--public-key` and `--trust`, separate from the existing council files. The private signing key can already exist, but it cannot share a path with an output or snapshot.

The envelope reuses the RC1 companion's restricted JCS and Ed25519 signature over the SHA-256 payload digest; the signed payload binds the item digest, previous envelope digest, author, timestamp, local profile/version, suite, role and key ID. Beacon's own receipt profile is different. RC1 `legacy-verify` additionally validates a detection-specific payload, which these change receipts do not claim to be. The tests can call RC1's underlying legacy envelope verifier directly. No notary, log inclusion, trusted time, independently sourced population, or OVERT assurance level is claimed. Replay, deletion or replacement of an entire snapshot with another valid snapshot requires a separately trusted checkpoint or publication history to detect.

Run `python3 scripts/test-overt-council.py` with Node.js and Playwright (including Chromium) installed. If Playwright is installed outside the checkout, set `PLAYWRIGHT_MODULE` to its module directory. Set `OVERT_RC1_ROOT` to the checksum-verified RC1 companion directory to additionally verify the envelopes with RC1.

To reproduce the separate Q2/Q3 must-fail results, run this with the checksum-verified OVERT 2.0 RC1 companion and a Foundry clone containing PR #39 commit `d762513`:

```sh
python3 scripts/overt_council_must_fail.py --rc1-root /path/to/rc1 --foundry-repo /path/to/foundry
```

The script prints the results captured in `data/overt-council-must-fail.json` and exits nonzero if a runnable check fails. It does not run the proposed RC2 vectors for which there is no applicable fixture or evaluator. These results are separate from the signed council snapshot, and conformance remains unassessed.
