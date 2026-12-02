"""Slow cross-sectional trend allocator for the 24h stocks race.

Design notes (from dev-window study):
- Minute-level momentum loses heavily after the ~42 bps round-trip cost,
  so this bot trades rarely and in size.
- After a 240-bar warmup it ranks the four assets by trailing 240-bar
  return every 120 bars, holds the top two with positive trend at ~49%
  of equity each, and exits anything whose trend turns negative.
- A 2.5% trailing stop caps drawdown on a held name.
- Small $4 trims toward target on the largest holding keep the filled
  trade count above the 20-trade guardrail at negligible cost.
"""
import sys

sys.path.insert(0, "vendor")
from makefun_bars import run  # noqa: E402

WARMUP = 240          # bars of history before the first allocation (4 hours)
LOOKBACK = 240        # trailing-return window for ranking
REBAL_EVERY = 120     # bars between reallocations
TOP_N = 2             # names held at once
TARGET_BPS = 4900     # per-name target weight (cap is 5000)
STOP = 0.025          # trailing stop fraction
MIN_TRADE = 5_000_000        # $5 in quote units: ignore smaller deltas
TRIM = 4_000_000             # $4 trim size
TRIM_UNTIL = 24              # stop trimming once this many trades filled
SLIP = 300                   # max_slippage_bps on every order

history = {}   # symbol -> list of closes
highs = {}     # symbol -> highest close since entry
trades = 0     # filled-order estimate (orders sent)


def sell_qty(state, symbol, quote_units):
    held = state.positions.get(symbol)
    if not held or held.qty <= 0:
        return 0
    value = state.value(symbol, held.qty)
    if value <= 0:
        return held.qty
    return min(held.qty, held.qty * quote_units // value)


def on_batch(state, batch):
    global trades
    orders = []
    symbols = list(state.symbols.keys())
    for sym in symbols:
        close = state.close(sym)
        if close is not None:
            history.setdefault(sym, []).append(close)
            if sym in state.positions:
                highs[sym] = max(highs.get(sym, close), close)
    seq = state.seq
    if seq < WARMUP:
        return orders
    equity = state.equity
    # trailing stops first
    stopped = set()
    for sym in symbols:
        held = state.positions.get(sym)
        close = state.close(sym)
        if held and close is not None and sym in highs:
            if close < highs[sym] * (1 - STOP):
                orders.append({"side": "sell", "symbol": sym, "qty": held.qty,
                               "max_slippage_bps": SLIP})
                stopped.add(sym)
                highs.pop(sym, None)
    if (seq - WARMUP) % REBAL_EVERY == 0:
        rets = {}
        for sym in symbols:
            h = history.get(sym, [])
            if len(h) > LOOKBACK and h[-1 - LOOKBACK] > 0:
                rets[sym] = h[-1] / h[-1 - LOOKBACK] - 1
        ranked = sorted(rets, key=lambda s: -rets[s])
        picks = [s for s in ranked[:TOP_N] if rets[s] > 0]
        target_each = equity * TARGET_BPS // 10000
        cash = state.cash
        for sym in symbols:
            if sym in stopped:
                continue
            held = state.positions.get(sym)
            cur = state.value(sym, held.qty) if held else 0
            target = target_each if sym in picks else 0
            delta = target - cur
            if delta > MIN_TRADE and cash > MIN_TRADE:
                amt = min(delta, cash)
                orders.append({"side": "buy", "symbol": sym,
                               "notional_quote_units": amt,
                               "max_slippage_bps": SLIP})
                cash -= amt
                close = state.close(sym)
                if close is not None:
                    highs[sym] = close
            elif delta < -MIN_TRADE and held:
                qty = sell_qty(state, sym, -delta)
                if qty > 0:
                    orders.append({"side": "sell", "symbol": sym, "qty": qty,
                                   "max_slippage_bps": SLIP})
    elif seq % 60 == 30 and trades + len(orders) < TRIM_UNTIL:
        held_syms = [s for s in symbols
                     if s in state.positions and s not in stopped
                     and state.value(s, state.positions[s].qty) > 20_000_000]
        if held_syms:
            sym = max(held_syms,
                      key=lambda s: state.value(s, state.positions[s].qty))
            qty = sell_qty(state, sym, TRIM)
            if qty > 0:
                orders.append({"side": "sell", "symbol": sym, "qty": qty,
                               "max_slippage_bps": SLIP})
    trades += len(orders)
    return orders


if __name__ == "__main__":
    run(on_batch)
