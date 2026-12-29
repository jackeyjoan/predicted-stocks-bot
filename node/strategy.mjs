// Steady Harbor strategy: diversified, low-turnover, variance-averse.
// MPPM(gamma=10) punishes volatility heavily, so the book targets a
// modest gross exposure spread across liquid large caps and ETFs,
// rebalanced only when a position drifts far from its target weight.
// No leverage, no shorting, no concentrated bets: steady compounding
// beats lottery variance under this scorer.

export const UNIVERSE = [
  { symbol: 'SPY', weight: 0.16 },
  { symbol: 'QQQ', weight: 0.10 },
  { symbol: 'AAPL', weight: 0.07 },
  { symbol: 'MSFT', weight: 0.07 },
  { symbol: 'NVDA', weight: 0.05 },
  { symbol: 'AMZN', weight: 0.05 },
  { symbol: 'GOOGL', weight: 0.05 },
  { symbol: 'META', weight: 0.04 },
  { symbol: 'BRK.B', weight: 0.05 },
  { symbol: 'JPM', weight: 0.04 },
  { symbol: 'XOM', weight: 0.04 },
  { symbol: 'UNH', weight: 0.03 },
];

export const GROSS_TARGET = 0.75; // keep 25% cash buffer
export const DRIFT_BAND = 0.35; // rebalance only past 35% relative drift
export const MIN_TRADE_USD = 250; // ignore dust trades (fees/slippage)

// Decide orders for one tick. positions: Map symbol -> {qty, markPrice}.
// prices: Map symbol -> last price. equity: account equity in USD.
// Returns [{symbol, side, qty}] with qty as a decimal string.
export function planOrders({ equity, positions, prices }) {
  const orders = [];
  if (!(equity > 0)) return orders;
  for (const { symbol, weight } of UNIVERSE) {
    const price = prices.get(symbol);
    if (!(price > 0)) continue;
    const targetUsd = equity * GROSS_TARGET * weight;
    const held = positions.get(symbol);
    const heldUsd = held ? held.qty * (held.markPrice || price) : 0;
    const drift = targetUsd > 0 ? Math.abs(heldUsd - targetUsd) / targetUsd : 0;
    if (heldUsd > 0 && drift < DRIFT_BAND) continue;
    const deltaUsd = targetUsd - heldUsd;
    if (Math.abs(deltaUsd) < MIN_TRADE_USD) continue;
    const qty = Math.abs(deltaUsd) / price;
    // Whole shares keep fills clean and avoid fractional dust.
    const whole = Math.floor(qty);
    if (whole < 1) continue;
    orders.push({
      symbol,
      side: deltaUsd > 0 ? 'buy' : 'sell',
      qty: String(whole),
    });
  }
  return orders;
}

// Self-test with synthetic prices: first tick builds the book (>=10 orders),
// second tick inside the drift band does nothing.
if (process.argv[1] && process.argv[1].endsWith('strategy.mjs')) {
  const prices = new Map(UNIVERSE.map((u, i) => [u.symbol, 100 + i * 37]));
  const first = planOrders({ equity: 100000, positions: new Map(), prices });
  console.log('initial orders:', first.length, first.map((o) => `${o.side} ${o.qty} ${o.symbol}`).join('; '));
  const positions = new Map(first.map((o) => [o.symbol, { qty: Number(o.qty), markPrice: prices.get(o.symbol) }]));
  const second = planOrders({ equity: 100000, positions, prices });
  console.log('rebalance orders inside band:', second.length);
}
