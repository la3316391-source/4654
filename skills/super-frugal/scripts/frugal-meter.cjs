#!/usr/bin/env node
// frugal-meter.cjs - read-only cost meter for DeepSeek official-line sessions.
// Parses ~/.dsh/sessions/**/session.v4.jsonl.zstd (multi-frame zstd), sums per-request
// usage, and prices it with the official 2026 price table (peak / off-peak).
'use strict';
const fs = require('fs');
const path = require('path');
const zlib = require('zlib');

const PRICES = {
  'deepseek-flash':   { hit: [0.003, 0.006], miss: [0.15, 0.30], out: [0.60, 1.20] },
  'deepseek-v4-pro':  { hit: [0.022, 0.044], miss: [0.66, 1.32], out: [1.98, 3.96] },
};
const DEFAULT_PRICE = PRICES['deepseek-flash'];
const MAGIC = Buffer.from([0x28, 0xb5, 0x2f, 0xfd]);
const SESSION_ROOT = path.join(process.env.USERPROFILE || '.', '.dsh', 'sessions');

function argv() {
  const a = process.argv.slice(2);
  const o = { now: false, days: 0, session: '', top: 5, json: false, all: true };
  for (let i = 0; i < a.length; i++) {
    const k = a[i];
    if (k === '--now') o.now = true;
    else if (k === '--json') o.json = true;
    else if (k === '--days') o.days = Number(a[++i] || 1);
    else if (k === '--session') o.session = String(a[++i] || '');
    else if (k === '--top') o.top = Number(a[++i] || 5);
  }
  return o;
}

// Beijing wall clock from an epoch-ms timestamp.
function bj(ms) {
  const d = new Date(ms + 8 * 3600 * 1000);
  return { dow: d.getUTCDay(), h: d.getUTCHours(), m: d.getUTCMinutes(), iso: d.toISOString().slice(0, 16).replace('T', ' ') };
}
// Peak = Mon-Fri, 09:00-12:00 and 14:00-18:00 Beijing time (CN public holidays not modelled).
function isPeak(ms) {
  const t = bj(ms);
  if (t.dow === 0 || t.dow === 6) return false;
  return (t.h >= 9 && t.h < 12) || (t.h >= 14 && t.h < 18);
}
function nextOffPeak(ms) {
  let t = ms;
  for (let i = 0; i < 60 * 24 * 8; i++) {
    t = Math.floor(t / 60000) * 60000 + 60000;
    if (!isPeak(t)) return t;
  }
  return null;
}

function expandZstd(file) {
  const buf = fs.readFileSync(file);
  const out = [];
  let off = 0;
  while (off < buf.length) {
    const start = buf.indexOf(MAGIC, off);
    if (start < 0) break;
    let end = buf.indexOf(MAGIC, start + 4);
    while (true) {
      const slice = buf.subarray(start, end < 0 ? buf.length : end);
      try { out.push(zlib.zstdDecompressSync(slice)); break; }
      catch (e) {
        if (end < 0) { return Buffer.concat(out); }
        const nb = buf.indexOf(MAGIC, end + 4);
        if (nb < 0) { try { out.push(zlib.zstdDecompressSync(buf.subarray(start))); } catch (_) {} return Buffer.concat(out); }
        end = nb;
      }
    }
    off = end < 0 ? buf.length : end;
  }
  return Buffer.concat(out);
}

function sessionFiles(filter) {
  if (!fs.existsSync(SESSION_ROOT)) return [];
  const files = [];
  const walk = (dir) => {
    let ents;
    try { ents = fs.readdirSync(dir, { withFileTypes: true }); } catch (_) { return; }
    for (const e of ents) {
      const full = path.join(dir, e.name);
      if (e.isDirectory()) { walk(full); continue; }
      if (!/^session.*\.jsonl(\.zstd)?$/.test(e.name)) continue;
      if (filter && full.indexOf(filter) < 0) continue;
      files.push({ id: e.name.replace(/\.jsonl(\.zstd)?$/, ''), name: path.basename(dir), file: full });
    }
  };
  walk(SESSION_ROOT);
  return files;
}

function readRecords(entry) {
  let text;
  try {
    text = entry.file.endsWith('.zstd') ? expandZstd(entry.file).toString('utf8') : fs.readFileSync(entry.file, 'utf8');
  } catch (e) { return { error: e.message, rows: [] }; }
  const rows = [];
  for (const line of text.split('\n')) {
    if (!line.trim()) continue;
    let r;
    try { r = JSON.parse(line); } catch (_) { continue; }
    if (r.type !== 'assistant/message') continue;
    const u = r.data && r.data.usage;
    const src = r.data && r.data.message && r.data.message.source;
    if (!u || !u.inputTokens) continue;
    rows.push({
      ms: r.time || 0,
      model: (src && src.model) || 'deepseek-flash',
      input: u.inputTokens || 0,
      cached: u.cacheReadTokens || 0,
      out: u.outputTokens || 0,
    });
  }
  rows.sort((a, b) => a.ms - b.ms);
  return { rows };
}

function price(rows) {
  const agg = { n: 0, input: 0, cached: 0, out: 0, cost: 0, peakCost: 0, offCost: 0, peakTok: 0, byModel: {}, rows: [] };
  for (const r of rows) {
    const p = PRICES[r.model] || DEFAULT_PRICE;
    const peak = isPeak(r.ms);
    // DSH usage: inputTokens 是未缓存输入（cacheReadTokens 另计，totalTokens = input + cacheRead + cacheWrite + output）
    const miss = Math.max(0, r.input);
    const px = peak ? 1 : 0;
    const c = (r.cached * p.hit[px] + miss * p.miss[px] + r.out * p.out[px]) / 1e6;
    agg.n++; agg.input += miss + r.cached; agg.cached += r.cached; agg.out += r.out; agg.cost += c;
    if (peak) { agg.peakCost += c; agg.peakTok += r.input; } else agg.offCost += c;
    agg.byModel[r.model] = (agg.byModel[r.model] || 0) + c;
    agg.rows.push({ ...r, cost: c, peak, miss });
  }
  // What the same tokens would have cost entirely off-peak.
  agg.offPeakEquivalent = 0;
  for (const r of agg.rows) {
    const p = PRICES[r.model] || DEFAULT_PRICE;
    agg.offPeakEquivalent += (r.cached * p.hit[0] + r.miss * p.miss[0] + r.out * p.out[0]) / 1e6;
  }
  return agg;
}

const usd = v => '$' + v.toFixed(v < 0.01 ? 5 : v < 1 ? 4 : 2);
const k = v => (v >= 1e6 ? (v / 1e6).toFixed(2) + 'M' : v >= 1e3 ? (v / 1e3).toFixed(1) + 'K' : String(v));

function printNow() {
  const now = Date.now();
  const t = bj(now);
  const peak = isPeak(now);
  const no = nextOffPeak(now);
  console.log('Beijing now : ' + t.iso + ' (dow ' + ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'][t.dow] + ')');
  console.log('Window      : ' + (peak ? 'PEAK  (2x price)' : 'OFF-PEAK (1x price, half of peak)'));
  if (peak) console.log('Off-peak in : ' + Math.round((no - now) / 60000) + ' min -> ' + bj(no).iso + ', saving 50% if deferred');
  else console.log('Off-peak until: next peak starts 09:00 or 14:00 Beijing (Mon-Fri)');
}

function main() {
  const o = argv();
  if (o.now) { printNow(); return; }

  let files = sessionFiles(o.session);
  if (o.days > 0) {
    const cut = Date.now() - o.days * 86400000;
    files = files.filter(f => { try { return fs.statSync(f.file).mtimeMs >= cut; } catch (_) { return false; } });
  }
  if (!files.length) { console.log('No session logs found under ' + SESSION_ROOT + (o.session ? ' matching ' + o.session : '')); return; }

  let total = { n: 0, input: 0, cached: 0, out: 0, cost: 0, peakCost: 0, offCost: 0, peakTok: 0, offPeakEquivalent: 0, byModel: {}, rows: [] };
  const per = [];
  for (const f of files) {
    const { rows, error } = readRecords(f);
    if (error) { per.push({ id: f.name, error }); continue; }
    if (!rows.length) continue;
    const a = price(rows);
    per.push({ id: f.name, agg: a });
    for (const key of ['n', 'input', 'cached', 'out', 'cost', 'peakCost', 'offCost', 'peakTok', 'offPeakEquivalent']) total[key] += a[key];
    for (const [m, c] of Object.entries(a.byModel)) total.byModel[m] = (total.byModel[m] || 0) + c;
    total.rows.push(...a.rows.map(r => ({ ...r, sid: f.name })));
  }

  if (o.json) { console.log(JSON.stringify({ total, per, sessions: per.length }, null, 2)); return; }

  const hit = total.input ? total.cached / total.input : 0;
  const outShare = total.cost ? (total.rows.reduce((s, r) => { const p = PRICES[r.model] || DEFAULT_PRICE; return s + (r.out * p.out[r.peak ? 1 : 0]) / 1e6; }, 0) / total.cost) : 0;
  console.log('sessions : ' + per.filter(p => p.agg).length + '   requests: ' + total.n);
  console.log('tokens   : input ' + k(total.input) + '  cached ' + k(total.cached) + '  miss ' + k(Math.max(0, total.input - total.cached)) + '  output ' + k(total.out));
  console.log('cache hit: ' + (hit * 100).toFixed(1) + '%   ' + (hit >= 0.9 ? 'HEALTHY' : hit >= 0.85 ? 'WATCH' : 'BAD (prefix being broken)'));
  console.log('cost     : ' + usd(total.cost) + '   peak ' + usd(total.peakCost) + ' (' + (total.cost ? (total.peakCost / total.cost * 100).toFixed(0) : 0) + '%)   off-peak ' + usd(total.offCost));
  console.log('if all off-peak: ' + usd(total.offPeakEquivalent) + '  -> could have saved ' + usd(Math.max(0, total.cost - total.offPeakEquivalent)) + ' (' + (total.cost ? Math.max(0, (1 - total.offPeakEquivalent / total.cost) * 100).toFixed(0) : 0) + '%)');
  console.log('output share: ' + (outShare * 100).toFixed(0) + '% of cost' + (outShare > 0.5 ? '  (thinking/output heavy: shorten answers)' : ''));
  console.log('by model : ' + Object.entries(total.byModel).map(([m, c]) => m + ' ' + usd(c)).join('  '));
  console.log('avg/req  : ' + usd(total.n ? total.cost / total.n : 0));

  if (per.length > 1) {
    console.log('\ntop sessions:');
    per.filter(p => p.agg).sort((a, b) => b.agg.cost - a.agg.cost).slice(0, 8)
      .forEach(p => console.log('  ' + usd(p.agg.cost).padEnd(9) + k(p.agg.input).padStart(7) + ' in  ' + (p.agg.input ? (p.agg.cached / p.agg.input * 100).toFixed(0) : '0') + '% hit  ' + p.id));
  }
  console.log('\nmost expensive requests:');
  total.rows.sort((a, b) => b.cost - a.cost).slice(0, o.top)
    .forEach((r, i) => console.log('  ' + (i + 1) + '. ' + usd(r.cost).padEnd(9) + k(r.input).padStart(7) + ' in ' + k(r.cached).padStart(7) + ' hit ' + k(r.out).padStart(5) + ' out  ' + (r.peak ? 'PEAK' : 'off ') + '  ' + r.model));
}

main();
