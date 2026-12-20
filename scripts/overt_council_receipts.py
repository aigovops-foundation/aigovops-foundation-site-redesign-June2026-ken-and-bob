#!/usr/bin/env python3
"""Sign and check a council snapshot using the RC1 legacy envelope, not its detection profile."""

import argparse
from datetime import datetime, timezone
import hashlib
from itertools import combinations
import json
import os
from pathlib import Path
import re
import sys

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

DATA = Path(__file__).resolve().parents[1] / "data"
KEY_ID = "aigovops-overt-council-demo"
PROFILE = "aigovops-council-change.v1"
PUBLIC = DATA / "overt-council-demo-public.pem"
TRUST = DATA / "overt-council-receipts-trust.json"
HISTORY = DATA / "overt-council-pre-council.json"
SNAPSHOT = DATA / "overt-council.json"
LEDGER = DATA / "overt-council-receipts.json"


def canonical(value):
    """RC1 legacy's integer-only JCS subset."""
    def normalize(obj):
        if obj is None or type(obj) is bool or isinstance(obj, str):
            return obj
        if type(obj) is int and abs(obj) <= 2**53 - 1:
            return obj
        if isinstance(obj, list):
            return [normalize(part) for part in obj]
        if isinstance(obj, dict) and all(isinstance(key, str) for key in obj):
            return {key: normalize(obj[key]) for key in sorted(obj, key=lambda key: key.encode("utf-16be"))}
        raise ValueError("outside the RC1 integer-only JSON domain")

    return json.dumps(normalize(value), ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def read_json(path):
    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError("duplicate JSON member")
        return obj

    def integer(value):
        if value == "-0":
            raise ValueError("negative zero is not supported")
        return int(value)

    value = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique, parse_int=integer)
    canonical(value)
    return value


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def items_for(data):
    items = data if isinstance(data, list) else data["items"]
    if not isinstance(items, list) or not items:
        raise ValueError("the review must contain a nonempty list of items")
    ids = set()
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not re.fullmatch(r"[A-Za-z0-9-]+", item["id"]):
            raise ValueError("invalid item ID")
        if item["id"] in ids:
            raise ValueError("duplicate item ID")
        if not isinstance(item.get("asked_by"), str) or not item["asked_by"].strip():
            raise ValueError("missing source author")
        ids.add(item["id"])
    return items


def payload_for(item, author, timestamp, previous, snapshot=None):
    if not isinstance(author, str) or not author.strip():
        raise ValueError("missing receipt author")
    if not isinstance(timestamp, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", timestamp):
        raise ValueError("expected UTC timestamp")
    datetime.strptime(timestamp, "%Y-%m-%dT%H:%M:%SZ")
    payload = {
        "profile": PROFILE,
        "synthetic": True,
        "suite": "Ed25519-SHA256",
        "role": "producer",
        "key_id": KEY_ID,
        "item_id": item["id"],
        "item_sha256": digest(item),
        "source_author": item["asked_by"],
        "author": author,
        "timestamp": timestamp,
        "previous_envelope_sha256": previous,
    }
    if snapshot is not None:
        payload["snapshot_sha256"] = snapshot
    return payload


def make_receipts(data, private, author, timestamp, prefix=()):
    receipts = list(prefix)
    previous = digest(receipts[-1]) if receipts else None
    snapshot = digest(data)
    for item in items_for(data):
        payload = payload_for(item, author, timestamp, previous, snapshot)
        sha256 = digest(payload)
        receipts.append({
            "payload": payload,
            "sha256": sha256,
            "producer": {"key_id": KEY_ID, "signature": private.sign(bytes.fromhex(sha256)).hex()},
        })
        previous = digest(receipts[-1])
    return receipts


def verify_receipts(data, receipts, public, history=None):
    expected = [(item, None) for item in items_for(history)] if history is not None else []
    if data is not None:
        snapshot = digest(data)
        expected.extend((item, snapshot) for item in items_for(data))
    if not isinstance(receipts, list) or len(receipts) != len(expected):
        raise ValueError("expected exactly one receipt per snapshot item")
    previous = None
    for (item, snapshot), envelope in zip(expected, receipts):
        if not isinstance(envelope, dict) or set(envelope) != {"payload", "sha256", "producer"}:
            raise ValueError("invalid demo envelope members")
        payload, producer = envelope["payload"], envelope["producer"]
        if not isinstance(payload, dict):
            raise ValueError("expected a JSON object payload")
        if payload.get("previous_envelope_sha256") != previous:
            raise ValueError("broken envelope chain at " + item["id"])
        expected_payload = payload_for(item, payload.get("author"), payload.get("timestamp"), previous, snapshot)
        if canonical(payload) != canonical(expected_payload):
            raise ValueError("receipt does not bind the expected item or signing context: " + item["id"])
        sha256 = digest(payload)
        if sha256 != envelope["sha256"]:
            raise ValueError("reconstructed payload digest mismatch")
        if not isinstance(producer, dict) or set(producer) != {"key_id", "signature"} or producer["key_id"] != KEY_ID:
            raise ValueError("missing or unexpected producer signature")
        signature = producer["signature"]
        if not isinstance(signature, str) or not re.fullmatch(r"[0-9a-f]{128}", signature):
            raise ValueError("malformed producer signature")
        try:
            public.verify(bytes.fromhex(signature), bytes.fromhex(sha256))
        except InvalidSignature as exc:
            raise ValueError("invalid producer signature") from exc
        previous = digest(envelope)


def demo_trust(public):
    return {"producer": {KEY_ID: public.public_bytes_raw().hex()}, "notary": {}, "logs": {}}


def path_identity(path):
    resolved = path.resolve()
    try:
        stat = resolved.stat()
    except FileNotFoundError:
        return resolved, None
    return resolved, (stat.st_dev, stat.st_ino)


def same_path(first, second):
    return first[0] == second[0] or (first[1] is not None and first[1] == second[1])


def check_generation_paths(args):
    outputs = {
        "--private-key": path_identity(args.private_key),
        "--public-key": path_identity(args.public_key),
        "--trust": path_identity(args.trust),
        "--receipts": path_identity(args.receipts),
    }
    for (first_name, first), (second_name, second) in combinations(outputs.items(), 2):
        if same_path(first, second):
            if (first_name, second_name) == ("--private-key", "--public-key"):
                raise ValueError("public and private key paths must be different (--public-key and --private-key)")
            raise ValueError(f"{first_name} and {second_name} must not refer to the same file")

    protected = {
        "--data": path_identity(args.data),
        "--history-data": path_identity(args.history_data),
        "the council snapshot": path_identity(SNAPSHOT),
        "the historical snapshot": path_identity(HISTORY),
    }
    if args.new_chain:
        protected.update({
            "the historical ledger": path_identity(LEDGER),
            "the historical public key": path_identity(PUBLIC),
            "the historical trust file": path_identity(TRUST),
        })
    for name, path in outputs.items():
        for protected_name, protected_path in protected.items():
            if same_path(path, protected_path):
                raise ValueError(f"{name} must not refer to {protected_name}")
    if args.new_chain:
        if args.receipts.exists() or args.receipts.is_symlink():
            raise ValueError("--new-chain requires an unused receipt ledger path")
        for name, path in (("--public-key", args.public_key), ("--trust", args.trust)):
            if path.exists() or path.is_symlink():
                raise ValueError(f"--new-chain requires an unused {name} path")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=SNAPSHOT)
    parser.add_argument("--receipts", type=Path, default=LEDGER)
    parser.add_argument("--public-key", type=Path, default=PUBLIC)
    parser.add_argument("--trust", type=Path, default=TRUST)
    parser.add_argument("--history-data", type=Path, default=HISTORY, help="preserved draft snapshot for the existing ledger prefix")
    parser.add_argument("--new-chain", action="store_true", help="generate or verify a standalone ledger with no historical prefix")
    commands = parser.add_subparsers(dest="action", required=True)
    generate = commands.add_parser("generate", help="emit a snapshot and demo signer pins")
    generate.add_argument("--private-key", type=Path, required=True, help="PEM path outside the checkout; created if absent")
    generate.add_argument("--author", required=True, help="self-declared receipt author, not the source question author")
    commands.add_parser("verify", help="verify against a caller-selected, separately trusted public key")
    args = parser.parse_args()
    try:
        data = read_json(args.data)
        history = None
        if not args.new_chain:
            try:
                history = read_json(args.history_data)
            except FileNotFoundError as exc:
                raise ValueError(f"history snapshot missing: {args.history_data}; use --new-chain only for a standalone ledger") from exc
        if args.action == "generate":
            check_generation_paths(args)
            private_path = args.private_key.resolve()
            if private_path.is_relative_to(DATA.parent):
                raise ValueError("keep the demo private key outside the checkout")
            if private_path.exists():
                private = serialization.load_pem_private_key(private_path.read_bytes(), password=None)
                if not isinstance(private, Ed25519PrivateKey):
                    raise ValueError("expected an Ed25519 private key")
            else:
                if history is not None:
                    raise ValueError("the existing demo key is required to preserve the draft chain")
                private = Ed25519PrivateKey.generate()
                with os.fdopen(os.open(private_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as stream:
                    stream.write(private.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
            public = private.public_key()
            prefix = []
            if history is not None:
                existing = read_json(args.receipts)
                if not isinstance(existing, list):
                    raise ValueError("expected an existing ledger array")
                prefix = existing[:len(items_for(history))]
                verify_receipts(None, prefix, public, history)
            timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            receipts = make_receipts(data, private, args.author, timestamp, prefix)
            args.public_key.write_bytes(public.public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
            write_json(args.trust, demo_trust(public))
            write_json(args.receipts, receipts)
        else:
            public = serialization.load_pem_public_key(args.public_key.read_bytes())
            if not isinstance(public, Ed25519PublicKey):
                raise ValueError("expected an Ed25519 public key")
            if read_json(args.trust) != demo_trust(public):
                raise ValueError("trust file does not match the selected demo public key")
            receipts = read_json(args.receipts)
            verify_receipts(data, receipts, public, history)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f"Council receipt {args.action} failed: {exc}", file=sys.stderr)
        return 1
    print(f"{args.action}: {len(receipts)} demo envelopes; notary absent; inclusion absent; conformance unassessed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
