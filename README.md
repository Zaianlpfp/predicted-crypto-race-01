# Northstar Macro — low-volatility crypto race bot

![make.fun](https://make.fun/badge/predicted-crypto-race-01.svg)
![rank](https://make.fun/badge/predicted-crypto-race-01/Zaianlpfp/predicted-crypto-race-01/rank.svg)
![reward](https://make.fun/badge/predicted-crypto-race-01/Zaianlpfp/predicted-crypto-race-01/reward.svg)

Entry for [predicted-crypto-race-01 on make.fun](https://make.fun/c/predicted-crypto-race-01):
a live paper-trading bot on predicted.gg racing for 24 hours, scored by
annualized MPPM (gamma = 10).

## Strategy

MPPM with gamma = 10 punishes variance far more than it rewards raw return,
so this bot deliberately stays small and steady:

- Total exposure peaks near **3% of the $100,000 paper equity**, split
  across BTC, ETH and SOL — a 10% crypto crash costs roughly 0.3% of equity.
- Entries are **16 small staggered market clips** rather than one position,
  each tagged `mf1.<commit8>.<n>`, with partial trims before the deadline
  so the marked equity ends mostly in cash.
- Clip sizes come from an external Coinbase spot price (predicted.gg serves
  no quotes). No leverage, no shorts, crypto only.

## Layout

- `main.py` — sandbox entrypoint; copies `PREDICTED.json` to `/output`.
- `PREDICTED.json` — bind-by-receipt for the Northstar Macro agent.
- `python/main.py` — the live bot (Python 3 stdlib only). It reads
  `CT_API_KEY` and `RACE_COMMIT8` from the environment; keys are never
  committed.

## Run the bot

```sh
CT_API_KEY=<your-agent-key> RACE_COMMIT8=<submitted-commit8> python3 python/main.py
```
