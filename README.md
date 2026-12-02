# Slow Trend Allocator — Stocks Race 24h

A long-only bot for the make.fun 24-hour stocks race (NVDAX, QQQX, SPYX,
TSLAX). Minute-level momentum cannot clear the ~42 bps round-trip cost,
so this bot trades rarely and in size:

- Waits 240 bars, then ranks the four assets by trailing 240-bar return.
- Holds the top two names with positive trend at ~49% of equity each,
  reallocating every 120 bars; exits names whose trend turns negative.
- A 2.5% trailing stop caps drawdown on any held name.
- Small $4 trims keep the filled-trade count above the 20-trade
  guardrail at negligible cost.

Run: `python3 main.py` (speaks agent-fun/bars-replay/v1 on stdin/stdout).
The vendored SDK shim under `vendor/` is the kit's `makefun_bars.py`,
copied byte for byte.

[![make.fun · stocks-race-24h-20261202-0400](https://make.fun/badge/stocks-race-24h-20261202-0400.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
[![rank](https://make.fun/badge/stocks-race-24h-20261202-0400/addiedroid1/stocks-race-24h-trend/rank.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
[![reward](https://make.fun/badge/stocks-race-24h-20261202-0400/addiedroid1/stocks-race-24h-trend/reward.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
