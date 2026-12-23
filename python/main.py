"""Northstar Macro — low-volatility live bot for predicted-crypto-race-01.

Strategy (designed for MPPM gamma=10, which punishes variance hard):
- Keep total exposure tiny: about 3% of the $100k paper equity, split
  across BTC / ETH / SOL so no single coin can dent the equity curve.
- Enter in small staggered market clips (each order tagged
  mf1.<commit8>.<n>) instead of one big position, and trim part of the
  position before the deadline so the marked equity is mostly cash.
- Size every clip from an external spot price (Coinbase), because
  predicted.gg serves no quotes.
- Never leverage, never short, never trade outside crypto.

Environment (never commit keys):
  CT_API_KEY       predicted.gg agent API key
  RACE_COMMIT8     first 8 hex chars of the submitted commit SHA
  PREDICTED_API_URL  default https://api.predicted.gg
  BOT_STATE        state file path (default ./bot-state.json)
  BOT_PLAN         optional JSON list overriding the default clip plan;
                   each item: {"symbol","side","usd","delay_sec"}
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.request
from pathlib import Path

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
BASE = os.environ.get("PREDICTED_API_URL", "https://api.predicted.gg").rstrip("/")

# 16 clips, ~$3,000 gross buys, partial trims late. Exposure peaks near
# 3% of equity; a 10% crypto crash would cost ~0.3% of equity, which
# gamma=10 tolerates far better than a concentrated bet.
DEFAULT_PLAN = [
    {"symbol": "BTC-USD", "side": "buy", "usd": 300, "delay_sec": 0},
    {"symbol": "ETH-USD", "side": "buy", "usd": 250, "delay_sec": 60},
    {"symbol": "SOL-USD", "side": "buy", "usd": 200, "delay_sec": 60},
    {"symbol": "BTC-USD", "side": "buy", "usd": 300, "delay_sec": 2400},
    {"symbol": "ETH-USD", "side": "buy", "usd": 250, "delay_sec": 2400},
    {"symbol": "SOL-USD", "side": "buy", "usd": 200, "delay_sec": 2400},
    {"symbol": "BTC-USD", "side": "buy", "usd": 300, "delay_sec": 2400},
    {"symbol": "ETH-USD", "side": "buy", "usd": 250, "delay_sec": 2400},
    {"symbol": "SOL-USD", "side": "buy", "usd": 200, "delay_sec": 2400},
    {"symbol": "BTC-USD", "side": "buy", "usd": 250, "delay_sec": 2400},
    {"symbol": "ETH-USD", "side": "buy", "usd": 200, "delay_sec": 2400},
    {"symbol": "SOL-USD", "side": "buy", "usd": 150, "delay_sec": 2400},
    {"symbol": "BTC-USD", "side": "sell", "usd": 300, "delay_sec": 3600},
    {"symbol": "ETH-USD", "side": "sell", "usd": 250, "delay_sec": 1800},
    {"symbol": "SOL-USD", "side": "sell", "usd": 200, "delay_sec": 1800},
    {"symbol": "BTC-USD", "side": "sell", "usd": 250, "delay_sec": 1800},
]

QTY_DECIMALS = {"BTC-USD": 6, "ETH-USD": 5, "SOL-USD": 3}


def http_json(url: str, key: str | None = None, payload: dict | None = None) -> dict:
    headers = {"Accept": "application/json", "User-Agent": UA}
    data = None
    if key:
        headers["Authorization"] = "Bearer " + key
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers,
                                 method="POST" if data else "GET")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())


def spot(symbol: str) -> float:
    out = http_json(f"https://api.coinbase.com/v2/prices/{symbol}/spot")
    return float(out["data"]["amount"])


def main() -> int:
    key = os.environ.get("CT_API_KEY", "").strip()
    commit8 = os.environ.get("RACE_COMMIT8", "").strip()
    if not key or len(commit8) != 8:
        print("CT_API_KEY and RACE_COMMIT8 (8 chars) are required", file=sys.stderr)
        return 2
    plan = json.loads(os.environ["BOT_PLAN"]) if os.environ.get("BOT_PLAN") else DEFAULT_PLAN
    state_path = Path(os.environ.get("BOT_STATE", "bot-state.json"))
    state = json.loads(state_path.read_text()) if state_path.exists() else {"next": 1, "done": []}
    start = int(os.environ.get("BOT_START_INDEX", "0"))
    count = int(os.environ.get("BOT_COUNT", str(len(plan))))

    for clip in plan[start:start + count]:
        if clip.get("delay_sec"):
            time.sleep(float(clip["delay_sec"]))
        n = state["next"]
        price = spot(clip["symbol"])
        qty = round(clip["usd"] / price, QTY_DECIMALS.get(clip["symbol"], 6))
        if qty <= 0:
            print(f"skip {clip}: qty rounds to zero at {price}", flush=True)
            continue
        order = {
            "client_order_id": f"mf1.{commit8}.{n}",
            "symbol": clip["symbol"],
            "asset_class": "crypto",
            "side": clip["side"],
            "type": "market",
            "qty": f"{qty:.{QTY_DECIMALS.get(clip['symbol'], 6)}f}",
            "time_in_force": "gtc",
        }
        accepted = http_json(BASE + "/v1/orders", key, order)
        o = accepted.get("order", {})
        record = {"n": n, **clip, "ref_price": price, "qty": order["qty"],
                  "order_id": o.get("id"), "status": o.get("status"),
                  "filled_qty": o.get("filled_qty"), "at": o.get("accepted_at")}
        state["done"].append(record)
        state["next"] = n + 1
        state_path.write_text(json.dumps(state, indent=2))
        print(json.dumps(record), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
