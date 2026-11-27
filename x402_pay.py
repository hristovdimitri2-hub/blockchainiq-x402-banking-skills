#!/usr/bin/env python3
"""Pay-per-call client for Blockchain IQ's x402 API — one banking skill at a time.

Each skill is a single HTTP GET that answers 402 until it is paid. This client
reads the challenge, signs an EIP-3009 `TransferWithAuthorization` with your own
key, retries, and prints both the data and the settlement receipt. No account, no
API key, no signup: the wallet is the identity.

    python x402_pay.py --list
    python x402_pay.py stablecoin-reserves

Set the paying key in the environment, never in a file that gets committed:

    export X402_PRIVATE_KEY=0x...
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request

from eth_account import Account
from eth_account.messages import encode_typed_data

HOST = "https://www.blockchainiq.co"
UA = "blockchainiq-banking-skills/1.0 (+https://github.com/hristovdimitri2-hub)"

#: Every skill is one paid route from the public catalogue at /api/x402/v1.
#: The price is theirs; the list is here so a reader can see what this costs
#: before running anything.
SKILLS = {
    "stablecoin-reserves": ("/api/x402/v1/stablecoins", "$0.02"),
    "stablecoin-events": ("/api/x402/v1/stablecoins/events", "$0.02"),
    "stablecoin-history": ("/api/x402/v1/stablecoins/history", "$0.02"),
    "macro-indicators": ("/api/x402/v1/macro", "$0.05"),
    "event-risk": ("/api/x402/v1/event-risk", "$0.05"),
    "market-brief": ("/api/x402/v1/brief", "$0.01"),
}


def fetch(path: str, headers: dict) -> tuple:
    """Return (status, body, headers). A 402 is a normal answer here, not an error."""
    request = urllib.request.Request(HOST + path, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            return response.status, response.read().decode("utf-8", "replace"), \
                dict(response.headers)
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace"), \
            dict(getattr(exc, "headers", {}) or {})


def challenge_from(headers: dict, body: str) -> dict | None:
    """x402 v2 carries the challenge in the PAYMENT-REQUIRED header, base64."""
    for name, value in headers.items():
        if name.lower() in ("payment-required", "x-payment-required"):
            try:
                padded = value + "=" * (-len(value) % 4)
                return json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))
            except Exception:                                  # noqa: BLE001
                pass
    try:
        parsed = json.loads(body)
    except Exception:                                          # noqa: BLE001
        return None
    return parsed if parsed.get("accepts") else None


def sign_eip3009(accept: dict, private_key: str) -> tuple:
    """Sign the exact-scheme authorization. Returns (authorization, signature)."""
    account = Account.from_key(private_key)
    extra = accept.get("extra") or {}
    typed = {
        "types": {
            "EIP712Domain": [
                {"name": "name", "type": "string"},
                {"name": "version", "type": "string"},
                {"name": "chainId", "type": "uint256"},
                {"name": "verifyingContract", "type": "address"},
            ],
            "TransferWithAuthorization": [
                {"name": "from", "type": "address"},
                {"name": "to", "type": "address"},
                {"name": "value", "type": "uint256"},
                {"name": "validAfter", "type": "uint256"},
                {"name": "validBefore", "type": "uint256"},
                {"name": "nonce", "type": "bytes32"},
            ],
        },
        "primaryType": "TransferWithAuthorization",
        "domain": {
            "name": extra.get("name") or "USD Coin",
            "version": extra.get("version") or "2",
            "chainId": int(str(accept["network"]).split(":")[1]),
            "verifyingContract": accept["asset"],
        },
        "message": {
            "from": account.address,
            "to": accept["payTo"],
            "value": int(accept["amount"]),
            "validAfter": 0,
            "validBefore": int(time.time()) + int(accept.get("maxTimeoutSeconds") or 60),
            "nonce": os.urandom(32),
        },
    }
    signed = Account.sign_message(encode_typed_data(full_message=typed), private_key)
    message = typed["message"]
    authorization = {
        "from": message["from"],
        "to": message["to"],
        "value": str(message["value"]),
        "validAfter": str(message["validAfter"]),
        "validBefore": str(message["validBefore"]),
        "nonce": "0x" + message["nonce"].hex(),
    }
    signature = signed.signature.hex()
    return authorization, (signature if signature.startswith("0x") else "0x" + signature)


def decode_receipt(headers: dict) -> dict | None:
    """The settlement comes back in the Payment-Response header, base64 JSON."""
    for name, value in headers.items():
        if name.lower() in ("payment-response", "x-payment-response"):
            try:
                padded = value + "=" * (-len(value) % 4)
                return json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))
            except Exception:                                  # noqa: BLE001
                return None
    return None


def pay(skill: str, private_key: str, quiet: bool = False) -> dict:
    path, price = SKILLS[skill]
    status, body, headers = fetch(path, {"Accept": "application/json",
                                         "User-Agent": UA})
    if status == 200:
        return {"skill": skill, "path": path, "price": price, "paid": False,
                "status": status, "data": json.loads(body)}
    if status != 402:
        raise SystemExit("unexpected HTTP %s from %s: %s" % (status, path, body[:300]))

    challenge = challenge_from(headers, body)
    if not challenge or not challenge.get("accepts"):
        raise SystemExit("402 without a readable x402 challenge")
    accept = challenge["accepts"][0]
    authorization, signature = sign_eip3009(accept, private_key)
    payment = {
        "x402Version": int(challenge.get("x402Version", 2)),
        "accepted": dict(accept),
        "payload": {"signature": signature, "authorization": authorization},
    }
    for field in ("resource", "extensions"):
        if field in challenge:
            payment[field] = challenge[field]
    header = base64.urlsafe_b64encode(
        json.dumps(payment, separators=(",", ":")).encode("utf-8")
    ).decode("ascii").rstrip("=")

    status, body, headers = fetch(path, {"Accept": "application/json",
                                         "PAYMENT-SIGNATURE": header,
                                         "User-Agent": UA})
    result = {
        "skill": skill, "path": path, "price": price, "paid": status == 200,
        "status": status, "payer": authorization["from"],
        "receipt": decode_receipt(headers),
    }
    if status == 200:
        try:
            result["data"] = json.loads(body)
        except Exception:                                      # noqa: BLE001
            result["data"] = body[:2000]
    else:
        result["body"] = body[:500]
    if not quiet:
        print(json.dumps(result, indent=2)[:4000])
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("skill", nargs="?", help="one of --list")
    parser.add_argument("--list", action="store_true", help="show skills and prices")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args()

    if args.list or not args.skill:
        print("skill                 price   path")
        for name, (path, price) in SKILLS.items():
            print("%-21s %-7s %s" % (name, price, path))
        return 0
    if args.skill not in SKILLS:
        raise SystemExit("unknown skill %r — try --list" % args.skill)

    key = (os.getenv("X402_PRIVATE_KEY") or "").strip()
    if not key:
        raise SystemExit("set X402_PRIVATE_KEY first (a funded Base wallet)")
    pay(args.skill, key, quiet=args.json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
