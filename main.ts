// Steady Harbor sandbox entrypoint (predicted-stocks-week-01).
// The make.fun sandbox is offline and secret-free: the only scored job
// here is handing the signed bind receipt to the grader. Before copying,
// validate the receipt shape so a malformed PREDICTED.json fails loudly
// in dev instead of silently scoring zero at the deadline reading.
// Live trading lives in node/run.mjs on our own machine, never here.

import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const BOT_DIR = process.env.MAKEFUN_BOT_DIR ?? '/bot';
const OUTPUT_DIR = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';
const NONCE_RE = /^mf1:[a-z2-7]{40}$/;

function loadBindReceipt(dir: string): string {
  const raw = readFileSync(join(dir, 'PREDICTED.json'), 'utf8');
  const doc = JSON.parse(raw);
  const handle = doc?.handle;
  const nonce = doc?.order?.client_order_id;
  const signature = doc?.receipt?.signature;
  if (typeof handle !== 'string' || handle.length === 0) {
    throw new Error('PREDICTED.json: missing agent handle');
  }
  if (typeof nonce !== 'string' || !NONCE_RE.test(nonce)) {
    throw new Error('PREDICTED.json: bind nonce is not mf1:<40-char base32>');
  }
  if (typeof signature !== 'string' || signature.length === 0) {
    throw new Error('PREDICTED.json: missing signed receipt');
  }
  if (doc.order.symbol !== 'BTC-USD' || doc.order.status !== 'accepted') {
    throw new Error('PREDICTED.json: bind order must be the resting BTC-USD order');
  }
  console.log(`Steady Harbor bind ok: handle=${handle} nonce=${nonce}`);
  return raw;
}

try {
  const raw = loadBindReceipt(BOT_DIR);
  mkdirSync(OUTPUT_DIR, { recursive: true });
  // Byte-identical copy: the grader runs this twice and compares output.
  writeFileSync(join(OUTPUT_DIR, 'PREDICTED.json'), raw);
} catch (err) {
  console.error(`entrypoint failed: ${(err as Error).message}`);
  process.exit(1);
}
