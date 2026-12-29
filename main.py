"""Steady Harbor sandbox entrypoint (predicted-stocks-week-01).

Mirror of main.ts for the Python runtime: validate the signed bind
receipt in PREDICTED.json, then copy it byte-identically to the output
directory for the grader. No network, no secrets; live trading runs in
node/run.mjs on our own machine.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

NONCE_RE = re.compile(r"^mf1:[a-z2-7]{40}$")


def load_bind_receipt(bot_dir: Path) -> bytes:
    raw = (bot_dir / "PREDICTED.json").read_bytes()
    doc = json.loads(raw.decode("utf-8"))
    handle = doc.get("handle")
    order = doc.get("order") or {}
    receipt = doc.get("receipt") or {}
    if not isinstance(handle, str) or not handle:
        raise ValueError("PREDICTED.json: missing agent handle")
    nonce = order.get("client_order_id")
    if not isinstance(nonce, str) or not NONCE_RE.match(nonce):
        raise ValueError("PREDICTED.json: bind nonce is not mf1:<40-char base32>")
    if not receipt.get("signature"):
        raise ValueError("PREDICTED.json: missing signed receipt")
    if order.get("symbol") != "BTC-USD" or order.get("status") != "accepted":
        raise ValueError("PREDICTED.json: bind order must be the resting BTC-USD order")
    print(f"Steady Harbor bind ok: handle={handle} nonce={nonce}")
    return raw


def main() -> int:
    bot_dir = Path(os.environ.get("MAKEFUN_BOT_DIR", "/bot"))
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    try:
        raw = load_bind_receipt(bot_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "PREDICTED.json").write_bytes(raw)
    except (OSError, ValueError) as exc:
        print(f"entrypoint failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
