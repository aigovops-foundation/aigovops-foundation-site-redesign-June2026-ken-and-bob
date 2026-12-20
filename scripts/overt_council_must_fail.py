#!/usr/bin/env python3
"""Emit reproducible council results, separating RC2 gaps from related checks."""

import argparse
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

FOUNDRY_COMMIT = "d7625138cea278818478304322de9536f153968f"
CASES = (
    ("MF-004", "Q2", "Fresh quote with stale measurement", "Cap at Level 3 and leave binary identity unknown.",
     "No RC2 hardware fixture or appraisal verifier is available. RC1 does not assess measurement freshness."),
    ("Q2-reset-replay", "Q2", "Reset or replay on an operator-held root", "Refuse Level 4 without independent evidence against reset and replay.",
     "No hardware/assessor fixtures or executable RC2 custody appraisal are available."),
    ("Q2-custody", "Q2", "Missing independent custody evidence", "Refuse Level 4 when independent custody is not corroborated.",
     "RC1 does not assess custody or assign levels; no RC2 custody evaluator is available."),
    ("MF-005", "Q2", "Unpinned hardware bundle root", "Reject source authentication.",
     "No RC2 hardware bundle or verifier is available. The RC1 check below covers only a legacy receipt producer key."),
    ("MF-006", "Q3", "Declaration logged after the outage started", "Ignore the declaration for the existing outage.",
     "RC1 does not ingest declarations, independently expected epochs or authenticated outage boundaries."),
    ("MF-007", "Q3", "Same-epoch upload with 0x00 and no provisional record", "Reject or reclassify the upload; retain the timeliness gap.",
     "RC1 cannot check prior provisional records. Foundry's coverage helper consumes flags; it does not determine whether 0x00 was justified."),
    ("MF-008", "Q3", "Reserved bit 2 (0x04)", "Reject the reserved flag.",
     "No RC2 companion vector or parser is available. The Foundry check below covers only its own issuer."),
)


def result(case_id, decision, title, expected, status, tool, exit_code, output):
    return dict(id=case_id, decision=decision, title=title, expected=expected, status=status,
                tool=tool, exit_code=exit_code, output=output)


def run_rc1(root, scratch):
    trust_path = root / "examples/trust.json"
    command = [sys.executable, "-m", "overt_as_code", "legacy-verify", "examples/signed/scan-only.json",
               "--evaluations", "examples/detection/evaluations.json", "--trust"]

    def verify(pin, *flags):
        run = subprocess.run(command + [str(pin), *flags], cwd=root, text=True, capture_output=True, timeout=30)
        return run.returncode, json.loads(run.stdout or run.stderr)

    tool = "OVERT 2.0 RC1 companion 0.2.0 · legacy-verify"
    baseline_code, baseline = verify(trust_path)
    valid = (baseline_code == 0 and baseline.get("verifier_version") == "0.2.0"
             and baseline.get("integrity", {}).get("producer") == "verified"
             and baseline.get("additional_checks", {}).get("conformance_level") == "unassessed")
    trust = json.loads(trust_path.read_text())
    receipt = json.loads((root / "examples/signed/scan-only.json").read_text())
    del trust["producer"][receipt["producer"]["key_id"]]
    unpinned = scratch / "unpinned.json"
    unpinned.write_text(json.dumps(trust))
    code, output = verify(unpinned)
    check = output.get("first_failed_check")
    passed = valid and code == 1 and check == "untrusted producer key"
    yield result("RC1-unpinned-producer", "Q2", "Legacy receipt without a producer pin",
                 "Verify the original receipt and reject it when its producer pin is removed.",
                 "passed" if passed else "failed", tool, code,
                 f"Pinned receipt: exit {baseline_code}, producer {baseline.get('integrity', {}).get('producer')}; "
                 f"without pin: exit {code}, {check}. Not a hardware bundle appraisal.")
    code, output = verify(trust_path, "--require-notary", "--require-inclusion")
    missing = output.get("required_evidence_missing")
    passed = valid and code == 1 and missing == ["notary", "inclusion"]
    yield result("RC1-local-only", "Q3", "A producer-only receipt lacks independent anchoring",
                 "Verify the producer signature; refuse when notary and inclusion evidence are required.",
                 "passed" if passed else "failed", tool, code,
                 f"Default exit {baseline_code}; required evidence exit {code}. Missing: {json.dumps(missing)}. "
                 "This does not establish event time or perform a coverage check.")


def run_foundry(root, scratch):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    source = subprocess.run(["git", "-C", str(root), "show", f"{FOUNDRY_COMMIT}:api/foundry/evidence.py"],
                            capture_output=True, check=True, timeout=30)
    module = scratch / "foundry_evidence.py"
    module.write_bytes(source.stdout)
    foundry = runpy.run_path(str(module))
    tool = "Policy Foundry d762513 · ReceiptChain / contemporaneous_coverage_bp"
    key = Ed25519PrivateKey.generate()
    chain = foundry["ReceiptChain"](signer=key, arbiter_id="synthetic", tenant_id="synthetic")
    coverage = foundry["contemporaneous_coverage_bp"]
    before = coverage(chain.receipts, boundary_actions_seen=1)
    late = []
    for flag in (1, 2, 0):
        candidate = foundry["ReceiptChain"](signer=key, arbiter_id="synthetic", tenant_id="synthetic")
        candidate.emit("permit", {}, now_ns=600_000_000_000, flags=flag)
        errors = foundry["verify_chain"](candidate.receipts, {foundry["key_id"](key.public_key()): key.public_key()})
        late.append((coverage(candidate.receipts, boundary_actions_seen=1), errors))
    passed = before == 0 and late == [(0, []), (0, []), (10000, [])]
    yield result("Foundry-late-coverage", "Q3", "A signed late receipt must not erase a coverage gap",
                 "Keep 0/1 timely for delayed and reconstructed receipts; count the unflagged positive control.",
                 "passed" if passed else "failed", tool, None,
                 f"Before upload: {before} bp; delayed (0x01): {late[0][0]} bp; reconstructed (0x02): {late[1][0]} bp; "
                 f"unflagged control: {late[2][0]} bp. Signature/chain errors: {[errors for _, errors in late]}. "
                 "The expected count is supplied by the fixture; no event-time or declaration appraisal is performed.")
    try:
        chain.emit("permit", {}, now_ns=600_000_000_000, flags=4)
    except ValueError as exc:
        message = str(exc)
    else:
        message = "no error"
    counter, count = chain.counter, len(chain.receipts)
    passed = message == "flags bit 2 (0x04) is reserved and must not be set" and counter == count == 0
    yield result("Foundry-reserved-bit", "Q3", "Foundry issuer refuses the reserved flag",
                 "Reject 0x04 without advancing the counter or adding a receipt.",
                 "passed" if passed else "failed", tool, None, f"{message}; counter={counter}; receipts={count}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rc1-root", type=lambda value: Path(value).resolve(), required=True,
                        help="unpacked, checksum-verified RC1 companion")
    parser.add_argument("--foundry-repo", type=Path, required=True, help="Foundry clone containing the pinned PR #39 commit")
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        scratch = Path(directory)
        rows = [result(*case[:4], "not-executable", None, None, case[4]) for case in CASES]
        rows += list(run_rc1(args.rc1_root, scratch))
        rows += list(run_foundry(args.foundry_repo, scratch))
    print(json.dumps({"conformance": "unassessed", "results": rows}, indent=2, ensure_ascii=False))
    return int(any(row["status"] == "failed" for row in rows))


if __name__ == "__main__":
    raise SystemExit(main())
