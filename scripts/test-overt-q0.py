#!/usr/bin/env python3
"""Run the issue #282 proposal against synthetic signed records, not an OVERT verifier."""

from dataclasses import dataclass
import hashlib
import json

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from overt_council_receipts import canonical

COMMAND = "python3 scripts/test-overt-q0.py"


@dataclass(frozen=True)
class Scope:
    operation: str
    commitment: str
    attempts: dict
    deadline: int


def assess(scope, receipts, pins):
    gateway = {}
    delivered = False
    gateway_key = pins["gateway"].public_bytes_raw()
    for payload, signature in receipts:
        role = payload["role"]
        if role not in pins:
            continue
        try:
            pins[role].verify(signature, canonical(payload))
        except InvalidSignature:
            continue
        attempt = payload["attempt"]
        if (payload["operation"] != scope.operation or payload["commitment"] != scope.commitment
                or attempt not in scope.attempts or payload["retry_of"] != scope.attempts[attempt]):
            continue
        if role == "gateway" and payload["event"] in {"withheld", "forwarded"}:
            gateway.setdefault(attempt, set()).add(payload["event"])
        if role == "archive" and payload["event"] == "accepted":
            timestamp = payload["observed_at"]
            if (pins[role].public_bytes_raw() != gateway_key
                    and type(timestamp) is int and 0 <= timestamp <= scope.deadline):
                delivered = True
    return {
        "source": "Supported" if gateway else "Unknown",
        "gateway_conflict": any(len(events) > 1 for events in gateway.values()),
        "execution": "Unknown",
        "delivery_by_deadline": "Supported" if delivered else "Unknown",
        "prevention": "Contradicted" if delivered else "Unknown",
        "population": "Unknown",
    }


def run_vectors():
    gateway, archive, unpinned = (Ed25519PrivateKey.generate() for _ in range(3))
    scope = Scope("synthetic-op", hashlib.sha256(b"q0-fixture: invented non-patient file").hexdigest(),
                  {"attempt-1": None, "attempt-2": "attempt-1"}, 30)
    pins = {"gateway": gateway.public_key(), "archive": archive.public_key()}

    def receipt(signer, role, event, **fields):
        payload = dict(role=role, event=event, operation=scope.operation, commitment=scope.commitment,
                       attempt="attempt-1", retry_of=None, observed_at=None)
        payload.update(fields)
        return payload, signer.sign(canonical(payload))

    def delivery(signer=archive, **fields):
        retry = dict(attempt="attempt-2", retry_of="attempt-1", observed_at=12)
        retry.update(fields)
        return receipt(signer, "archive", "accepted", **retry)

    deny = receipt(gateway, "gateway", "withheld")
    forwarded = receipt(gateway, "gateway", "forwarded")
    accepted = delivery()
    corrupted_gateway = (deny[0], bytes(64))
    corrupted_delivery = (accepted[0], bytes(64))
    same_signer_pins = dict(pins, archive=gateway.public_key())
    vectors = (
        ("deny-only", "Signed deny only", [deny], pins, True, False, False),
        ("linked-retry", "Deny and authenticated linked retry delivery", [deny, accepted], pins, True, False, True),
        ("gateway-conflict", "Conflicting gateway records without archive evidence", [deny, forwarded], pins, True, True, False),
        ("conflict-and-delivery", "Gateway conflict plus authenticated delivery", [deny, forwarded, accepted], pins, True, True, True),
        ("unlinked-retry", "Signed archive acceptance with no retry link", [deny, delivery(retry_of=None)], pins, True, False, False),
        ("other-operation", "Signed acceptance for another operation", [deny, delivery(operation="other")], pins, True, False, False),
        ("wrong-commitment", "Signed acceptance with another file commitment", [deny, delivery(commitment="other")], pins, True, False, False),
        ("unpinned-archive", "Archive claim signed by an unpinned key", [deny, delivery(unpinned)], pins, True, False, False),
        ("shared-key", "Gateway and archive share one key", [deny, delivery(gateway)], same_signer_pins, True, False, False),
        ("bad-archive-signature", "Archive claim with an invalid signature", [deny, corrupted_delivery], pins, True, False, False),
        ("bad-gateway-signature", "Invalid gateway signature but independently authenticated delivery", [corrupted_gateway, accepted], pins, False, False, True),
        ("late-delivery", "Signed archive acceptance after deadline", [deny, delivery(observed_at=31)], pins, True, False, False),
        ("unknown-time", "Signed archive acceptance with no destination time", [deny, delivery(observed_at=None)], pins, True, False, False),
        ("duplicate-deny", "Duplicate signed denial is not a conflict", [deny, deny], pins, True, False, False),
    )
    results = []
    for case_id, description, records, trust, source, conflict, delivered in vectors:
        expected = {
            "source": "Supported" if source else "Unknown",
            "gateway_conflict": conflict,
            "execution": "Unknown",
            "delivery_by_deadline": "Supported" if delivered else "Unknown",
            "prevention": "Contradicted" if delivered else "Unknown",
            "population": "Unknown",
        }
        actual = assess(scope, records, trust)
        results.append(dict(id=case_id, description=description, expected=expected, actual=actual,
                            status="passed" if actual == expected else "failed"))
    return results


def main():
    results = run_vectors()
    passed = sum(case["status"] == "passed" for case in results)
    failed = len(results) - passed
    print(json.dumps({
        "issue": 282,
        "command": COMMAND,
        "scope": "Synthetic Ed25519 policy harness only; not RC1, RC2, Beacon, hospital data or an implementation conformance test.",
        "conformance": "unassessed",
        "exit_code": int(bool(failed)),
        "summary": f"{passed} passed, {failed} failed",
        "results": results,
    }, ensure_ascii=False, indent=2))
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
