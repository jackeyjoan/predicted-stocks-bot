// Live runner for Steady Harbor on predicted.gg (paper trading).
// Reads CT_API_KEY and RACE_COMMIT8 from the environment, fetches reference
// prices from Stooq's public CSV, plans orders with strategy.mjs and places
// them tagged mf1.<commit8>.<n>. Run during NYSE regular hours.
import { UNIVERSE, planOrders } from './strategy.mjs';

const BASE = process.env.PREDICTED_API_URL || 'https://api.predicted.gg';
const KEY = process.env.CT_API_KEY;
const COMMIT8 = (process.env.RACE_COMMIT8 || '').toLowerCase();
if (!KEY) throw new Error('CT_API_KEY required');
if (!/^[0-9a-f]{8}$/.test(COMMIT8)) throw new Error('RACE_COMMIT8 must be 8 hex chars');

async function api(path, init = {}) {
  const res = await fetch(BASE + path, {
    ...init,
    headers: { 'content-type': 'application/json', authorization: `Bearer ${KEY}`, ...(init.headers || {}) },
  });
  const text = await res.text();
  if (!res.ok) throw new Error(`HTTP ${res.status} ${path}: ${text.slice(0, 300)}`);
  return JSON.parse(text);
}

async function referencePrice(symbol) {
  const stooqSymbol = symbol.replace('.', '-').toLowerCase() + '.us';
  const res = await fetch(`https://stooq.com/q/l/?s=${stooqSymbol}&f=sd2t2ohlcv&h&e=csv`);
  const csv = await res.text();
  const lines = csv.trim().split('\n');
  if (lines.length < 2) return null;
  const close = Number(lines[1].split(',')[6]);
  return Number.isFinite(close) && close > 0 ? close : null;
}

const account = await api('/v1/account');
const equity = Number(account.equity ?? account.cash ?? 100000);
const posDoc = await api('/v1/positions');
const posList = Array.isArray(posDoc) ? posDoc : posDoc.positions || [];
const positions = new Map(posList.map((p) => [p.symbol, { qty: Number(p.qty), markPrice: Number(p.mark_price || p.markPrice || 0) }]));
const prices = new Map();
for (const { symbol } of UNIVERSE) {
  const held = positions.get(symbol);
  const price = (held && held.markPrice > 0 ? held.markPrice : null) || (await referencePrice(symbol));
  if (price) prices.set(symbol, price);
  console.log(symbol, 'ref', price);
}
const orders = planOrders({ equity, positions, prices });
console.log('equity', equity, 'planned', orders.length);
let n = Number(process.env.ORDER_START_N || 1);
for (const order of orders) {
  const body = {
    client_order_id: `mf1.${COMMIT8}.${n++}`,
    symbol: order.symbol,
    asset_class: 'stock',
    side: order.side,
    qty: order.qty,
    type: 'market',
    time_in_force: 'day',
  };
  try {
    const accepted = await api('/v1/orders', { method: 'POST', body: JSON.stringify(body) });
    console.log('placed', body.client_order_id, order.side, order.qty, order.symbol, accepted.order?.status, accepted.order?.filled_qty);
  } catch (err) {
    console.log('refused', body.client_order_id, order.symbol, err.message);
  }
}
