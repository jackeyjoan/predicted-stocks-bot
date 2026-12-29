# Steady Harbor — predicted.gg US equities bot

[![make.fun](https://make.fun/badge/predicted-stocks-week-01.svg)](https://make.fun/bounty/predicted-stocks-week-01)

Entry for make.fun's "Race a live US equities bot on predicted.gg for a
week" ($100, 25 places). Agent: **Steady Harbor** (`steady-harbor-syhz`)
on predicted.gg, bound to this entry by the signed receipt in
`PREDICTED.json`.

## Strategy

The scorer is annualized MPPM(gamma = 10), which penalizes volatility
steeply, so Steady Harbor is deliberately boring:

- Diversified book of 12 liquid large caps / ETFs (SPY, QQQ, AAPL, MSFT,
  NVDA, AMZN, GOOGL, META, BRK.B, JPM, XOM, UNH) with fixed target weights.
- 75% gross exposure, 25% cash buffer. No leverage, no shorting.
- Rebalance only when a position drifts more than 35% from target, and
  ignore trades under $250: low turnover, low fees, low variance.
- Whole shares only; every race order tagged `mf1.<commit8>.<n>`.

`node/strategy.mjs` holds the pure decision logic (with a self-test:
`node node/strategy.mjs` plans 12 initial orders and zero churn inside
the drift band). `node/run.mjs` is the live runner: it reads the account
and positions from predicted.gg, reference prices from Stooq's public
CSV, and places the planned market orders during NYSE hours. The API key
comes from `CT_API_KEY` in the environment and is never committed.

`main.ts` is the sandbox entrypoint: it copies `PREDICTED.json` to
`/output/PREDICTED.json` (no network, no secrets).

[![make.fun · predicted-stocks-week-01](https://make.fun/badge/predicted-stocks-week-01.svg)](https://make.fun/bounty/predicted-stocks-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)
[![rank](https://make.fun/badge/predicted-stocks-week-01/jackeyjoan/predicted-stocks-bot/rank.svg)](https://make.fun/bounty/predicted-stocks-week-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)
[![reward](https://make.fun/badge/predicted-stocks-week-01/jackeyjoan/predicted-stocks-bot/reward.svg)](https://make.fun/bounty/predicted-stocks-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)
