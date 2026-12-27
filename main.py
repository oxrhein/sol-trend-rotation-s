"""Hourly SOL/USDC Paper Trading Challenge bot: trend rotation.

Long-only on the 7-symbol hourly universe, ranked by net PnL over a
forward window against buy-and-hold. The plan is defensive rotation:
every 6 bars, rank symbols by a blend of 18h and 9h momentum plus a
trend term (distance above the 24h mean), hold the top 3 only while
their score is positive, and sit in cash when nothing is trending.
Exposure halves while SOL itself is below its 24h mean, and any
position down 4% from cost is cut on the spot. Beating buy-and-hold
in a falling window comes from the cash; in a rising one, from
concentrating near the 25% weight cap in the strongest names.

Deterministic: no clock, no randomness, integer quote units only.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "vendor"))
import makefun_bars

LOOK = 18          # main momentum lookback, hourly bars
TREND = 24         # mean window for the trend term / SOL gate
REBALANCE = 6      # bars between rotation decisions
TOP_N = 3          # symbols held at once
TARGET_BPS = 2300  # target weight per position (cap is 2500)
STOP = 0.96        # cut a position worth less than 96% of its cost
# 4% is wide enough to survive hourly noise in the memecoin names,
# tight enough that one bad rotation cannot sink the window.
SLIPPAGE_BPS = 300

history = {}       # symbol -> [close, ...] in arrival order
orders_placed = 0


def score_symbol(closes):
    """Momentum blend plus trend distance, or None if history is short."""
    if len(closes) <= LOOK:
        return None
    mom = 0.6 * (closes[-1] / closes[-1 - LOOK] - 1.0) \
        + 0.4 * (closes[-1] / closes[-1 - LOOK // 2] - 1.0)
    window = closes[-TREND:] if len(closes) >= TREND else closes
    trend = closes[-1] / (sum(window) / len(window)) - 1.0
    return mom + 0.5 * trend


def sol_trend_ok():
    """True while SOL holds above its 24h mean (or history is short)."""
    closes = history.get("SOL", [])
    if len(closes) < TREND:
        return True
    return closes[-1] >= sum(closes[-TREND:]) / TREND


def on_batch(state, batch):
    global orders_placed
    for bar in batch["bars"]:
        history.setdefault(bar["symbol"], []).append(int(bar["c"]))
    if state.warming_up:
        return []

    orders = []

    # Stop-loss first, checked every bar, not just at rebalances.
    stopped = set()
    for symbol, holding in sorted(state.positions.items()):
        if holding.cost and state.value(symbol, holding.qty) < STOP * holding.cost:
            orders.append({"side": "sell", "symbol": symbol,
                           "qty": holding.qty,
                           "max_slippage_bps": SLIPPAGE_BPS})
            stopped.add(symbol)

    seq = state.seq - state.warmup_bars
    if seq <= LOOK or seq % REBALANCE != 0:
        orders_placed += len(orders)
        return orders

    scored = []
    for symbol in sorted(history):
        score = score_symbol(history[symbol])
        if score is not None and state.close(symbol) is not None:
            scored.append((score, symbol))
    if not scored:
        orders_placed += len(orders)
        return orders
    scored.sort(reverse=True)

    want = [symbol for score, symbol in scored[:TOP_N] if score > 0]
    # Guardrail insurance: min_trades is 8, so if nothing trended deep
    # into the window, take the least-bad names at half size.
    forced = False
    if not want and orders_placed == 0 and seq >= 36:
        want = [symbol for _, symbol in scored[:TOP_N]]
        forced = True

    for symbol, holding in sorted(state.positions.items()):
        if symbol not in want and symbol not in stopped:
            orders.append({"side": "sell", "symbol": symbol,
                           "qty": holding.qty,
                           "max_slippage_bps": SLIPPAGE_BPS})

    exposure = 1.0 if sol_trend_ok() else 0.5
    if forced:
        exposure *= 0.5
    cash = state.cash
    for symbol in want:
        if symbol in state.positions:
            continue
        target = int(state.equity * TARGET_BPS / 10000 * exposure)
        amount = min(target, cash, state.weight_room(symbol))
        if amount >= int(state.hello["fees"]["min_notional_quote_units"]):
            orders.append({"side": "buy", "symbol": symbol,
                           "notional_quote_units": amount,
                           "max_slippage_bps": SLIPPAGE_BPS})
            cash -= amount

    orders_placed += len(orders)
    return orders


if __name__ == "__main__":
    makefun_bars.run(on_batch)
