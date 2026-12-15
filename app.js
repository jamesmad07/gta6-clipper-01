/* ROTATION RADAR — Solana narrative rotation, measured live from CoinGecko.
 * Data: CoinGecko public API v3, no key. Cache 10 min. Fallback: real snapshot.
 * Methodology is documented in the Methodology section of the page. */
'use strict';

const API = 'https://api.coingecko.com/api/v3';
const CACHE_KEY = 'rr_cache_v1';
const CACHE_TTL = 10 * 60 * 1000;

const SECTORS = [
  { key: 'ai',         id: 'artificial-intelligence',    label: 'AI' },
  { key: 'defi',       id: 'decentralized-finance-defi', label: 'DeFi' },
  { key: 'depin',      id: 'depin',                      label: 'DePIN' },
  { key: 'rwa',        id: 'real-world-assets-rwa',      label: 'RWA' },
  { key: 'meme',       id: 'meme-token',                  label: 'Memes' },
  { key: 'solmeme',    id: 'solana-meme-coins',           label: 'Solana Memes' },
  { key: 'gaming',     id: 'gaming',                      label: 'Gaming' },
  { key: 'dex',        id: 'decentralized-exchange',     label: 'DEX' },
  { key: 'aiagents',   id: 'ai-agents',                   label: 'AI Agents' },
  { key: 'prediction', id: 'prediction-markets',          label: 'Prediction Mkts' },
  { key: 'tokstock',   id: 'tokenized-stock',             label: 'Tokenized Stocks' },
];

/* Sector membership: top 10 coins per CoinGecko category (snapshot 11 Dec 2026).
 * All prices/market caps are fetched LIVE in one /coins/markets?ids= call —
 * this keeps the whole app inside the free public API's ~6 calls/minute budget. */
const SECTOR_IDS = {
  ai: ["near", "bittensor", "pieverse", "venice-token", "staked-tao-root", "internet-computer", "render-token", "pearl-2", "kite-2", "grass"],
  defi: ["staked-ether", "hyperliquid", "wrapped-steth", "chainlink", "dai", "bitway", "uniswap", "spiko-amundi-overnight-swap-fund-eur", "aave", "ethena"],
  depin: ["bittensor", "render-token", "beldex", "bittorrent", "filecoin", "grass", "the-graph", "geodnet", "jasmycoin", "zebec-network"],
  rwa: ["figure-heloc", "chainlink", "stellar", "tether-gold", "hashnote-usyc", "ondo-us-dollar-yield", "spiko-amundi-overnight-swap-fund-eur", "blackrock-usd-institutional-digital-liquidity-fund", "quant-network", "pax-gold"],
  meme: ["dogecoin", "shiba-inu", "pepe", "memecore", "bianrensheng", "ape-and-pepe", "official-trump", "spx6900", "pudgy-penguins", "bonk"],
  solmeme: ["official-trump", "pudgy-penguins", "bonk", "dogwifcoin", "useless-3", "dog-go-to-the-moon-rune", "fartcoin", "comedian", "melania-meme", "baby-doge-coin"],
  gaming: ["beam-2", "geodnet", "floki", "gmt-token", "rollbit-coin", "decentraland", "axie-infinity", "the-sandbox", "immutable-x", "superfarm"],
  dex: ["hyperliquid", "uniswap", "aster-2", "pump-fun", "jupiter-exchange-solana", "lighter", "pancakeswap-token", "raydium", "aero", "curve-dao-token"],
  aiagents: ["venice-token", "kite-2", "fetch-ai", "virtual-protocol", "origintrail", "stp-network", "elsa", "iotex", "cortex-2", "holoworld"],
  prediction: ["rain", "predict-fun", "overtime", "dexsport", "cloudbank", "drift-protocol", "opinion", "kleros", "alpha-arcade", "augur-2"],
  tokstock: ["nvidia-bstocks", "nvidia-xstock", "spacex-bstocks-tokenized-stock", "circle-internet-group-bstock", "circle-xstock", "strategy-pp-variable-xstock", "spacex-xstocks", "microstrategy-xstock", "alphabet-bstocks-tokenized-stock", "alphabet-xstock"],
};
const ECO_IDS = ['solana', 'tether', 'usd-coin', 'usds', 'wrapped-bitcoin', 'chainlink', 'coinbase-wrapped-btc', 'ethena-usde'];
const ALL_IDS = [...new Set([...Object.values(SECTOR_IDS).flat(), ...ECO_IDS])];
const $ = s => document.querySelector(s);
const sleep = ms => new Promise(r => setTimeout(r, ms));
const sum = a => a.reduce((x, y) => x + y, 0);
const median = a => { if (!a.length) return 0; const s = [...a].sort((x, y) => x - y); return s[Math.floor(s.length / 2)]; };

function fmtMoney(v) {
  if (v == null || isNaN(v)) return '—';
  const a = Math.abs(v);
  if (a >= 1e12) return '$' + (v / 1e12).toFixed(2) + 'T';
  if (a >= 1e9) return '$' + (v / 1e9).toFixed(2) + 'B';
  if (a >= 1e6) return '$' + (v / 1e6).toFixed(1) + 'M';
  if (a >= 1e3) return '$' + (v / 1e3).toFixed(1) + 'K';
  return '$' + v.toFixed(2);
}
function fmtPrice(v) {
  if (v == null || isNaN(v)) return '—';
  if (v >= 1000) return '$' + v.toLocaleString('en-US', { maximumFractionDigits: 0 });
  if (v >= 1) return '$' + v.toFixed(2);
  if (v >= 0.01) return '$' + v.toFixed(4);
  return '$' + v.toFixed(6);
}
function fmtPct(v, d = 1) { return (v == null || isNaN(v)) ? '—' : (v >= 0 ? '+' : '') + v.toFixed(d) + '%'; }
function fmtFlow(v) { return (v == null || isNaN(v)) ? '—' : (v >= 0 ? '+' : '') + v.toFixed(3); }
function cls(v) { return v > 0 ? 'up' : v < 0 ? 'down' : 'flat'; }
function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c])); }

function sparkSVG(points, w = 110, h = 30, positive = true) {
  if (!points || points.length < 2) return '<span class="flat">—</span>';
  const min = Math.min(...points), max = Math.max(...points);
  const span = (max - min) || 1;
  const step = w / (points.length - 1);
  const pts = points.map((p, i) => `${(i * step).toFixed(1)},${(h - 3 - ((p - min) / span) * (h - 6)).toFixed(1)}`).join(' ');
  const col = positive ? '#14f195' : '#ff5c7a';
  return `<svg class="spark" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}"><polyline points="${pts}" fill="none" stroke="${col}" stroke-width="1.6"/></svg>`;
}

/* ---------------- data loading ---------------- */
async function fetchJSON(path, retries = 1) {
  const url = API + path;
  try {
    const r = await fetch(url, { headers: { Accept: 'application/json' } });
    if (r.status === 429 && retries > 0) { await sleep(6000); return fetchJSON(path, retries - 1); }
    if (!r.ok) throw new Error('HTTP ' + r.status);
    return await r.json();
  } catch (e) {
    if (retries > 0) { await sleep(1500); return fetchJSON(path, retries - 1); }
    throw e;
  }
}

function setProgress(pct, msg) {
  $('#loadFill').style.width = pct + '%';
  $('#loadMsg').textContent = msg;
}

async function loadLiveData() {
  // All six calls fire in parallel (~8s total) — well inside the free tier's
  // ~6 calls/minute budget. Each piece is independent: if one fails (the
  // onchain endpoint intermittently 401s without a key), that piece is left
  // null and filled from the snapshot by loadData() instead of failing all.
  const data = { capturedAt: new Date().toISOString(), source: 'live', sectors: {} };
  const jobs = {
    global: () => fetchJSON('/global'),
    trending: () => fetchJSON('/search/trending'),
    solPrice: () => fetchJSON('/simple/price?ids=solana&vs_currencies=usd&include_24hr_change=true'),
    solChart: () => fetchJSON('/coins/solana/market_chart?vs_currency=usd&days=30'),
    onchain: () => fetchJSON('/onchain/networks/solana/trending_pools?include=base_token&page=1'),
    markets: () => fetchJSON(
      '/coins/markets?vs_currency=usd&ids=' + encodeURIComponent(ALL_IDS.join(',')) +
      '&order=market_cap_desc&per_page=250&page=1&sparkline=true&price_change_percentage=7d%2C30d'),
  };
  const keys = Object.keys(jobs);
  let done = 0;
  const results = {};
  await Promise.all(keys.map(async k => {
    try { results[k] = await jobs[k](); }
    catch (e) { results[k] = null; }
    done++;
    setProgress(Math.round((done / keys.length) * 100), `Loading live data… ${done}/${keys.length}`);
  }));
  data.global = results.global;
  data.trending = results.trending;
  data.solPrice = results.solPrice;
  data.solChart = results.solChart;
  data.onchain = results.onchain;
  const all = results.markets;
  const byId = {};
  (all || []).forEach(c => { byId[c.id] = c; });
  data.allCoins = all || null;
  for (const s of SECTORS) {
    data.sectors[s.key] = {
      id: s.id, label: s.label,
      coins: SECTOR_IDS[s.key].map(id => byId[id]).filter(Boolean),
    };
  }
  data._failed = keys.filter(k => results[k] == null || (k === 'markets' && !(all || []).length));
  setProgress(100, 'Done.');
  return data;
}

async function loadSnapshot() {
  const r = await fetch('data/snapshot.json');
  if (!r.ok) throw new Error('snapshot unavailable');
  const s = await r.json();
  return {
    capturedAt: s.captured_at, source: 'snapshot', global: s.global, trending: s.trending,
    solPrice: null, solChart: s.sol_chart, solanaEco: s.solana_eco, onchain: s.onchain_trending,
    sectors: s.sectors,
  };
}

async function loadData() {
  try {
    const raw = localStorage.getItem(CACHE_KEY);
    if (raw) {
      const c = JSON.parse(raw);
      if (Date.now() - c.ts < CACHE_TTL && c.data) {
        setProgress(100, 'Loaded from cache.');
        return { ...c.data, source: c.data.source || 'live' };
      }
    }
  } catch (e) { /* cache unreadable — continue live */ }
  let d;
  try {
    d = await loadLiveData();
  } catch (e) {
    d = null;
  }
  const needSnap = !d || (d._failed && d._failed.length > 0);
  if (needSnap) {
    try {
      const s = await loadSnapshot();
      if (!d) return s; // nothing live at all
      // fill only the failed pieces from the snapshot
      if (!d.global) d.global = s.global;
      if (!d.trending) d.trending = s.trending;
      if (!d.solPrice) d.solPrice = s.solPrice;
      if (!d.solChart) d.solChart = s.solChart;
      if (!d.onchain) d.onchain = s.onchain;
      if (!d.allCoins) {
        d.allCoins = null;
        for (const k of Object.keys(d.sectors)) {
          if (!d.sectors[k].coins.length && s.sectors[k]) d.sectors[k] = { id: s.sectors[k].id, label: s.sectors[k].label, coins: s.sectors[k].coins };
        }
      }
      if (!d.solanaEco) d.solanaEco = s.solanaEco;
      d.source = 'mixed';
      d.snapshotAt = s.capturedAt;
    } catch (e) {
      if (!d) throw e; // no live data and no snapshot — nothing to show
    }
  }
  try { localStorage.setItem(CACHE_KEY, JSON.stringify({ ts: Date.now(), data: d })); } catch (e) {}
  return d;
}

/* ---------------- computation ---------------- */
function sectorStats(sec, totalMc) {
  // Top 10 coins per sector (live mode fetches exactly these; snapshot mode is trimmed to the same 10).
  const coins = (sec.coins || []).filter(c => c && c.market_cap).slice(0, 10);
  const mc = sum(coins.map(c => c.market_cap || 0));
  const mcAgo = field => sum(coins.map(c => {
    const pct = c[field];
    if (pct == null) return 0;
    return (c.market_cap || 0) / (1 + pct / 100);
  }));
  const mc7 = mcAgo('price_change_percentage_7d_in_currency');
  const mc30 = mcAgo('price_change_percentage_30d_in_currency');
  const ch7 = coins.map(c => c.price_change_percentage_7d_in_currency).filter(v => v != null);
  const ch30 = coins.map(c => c.price_change_percentage_30d_in_currency).filter(v => v != null);
  const gainers = ch7.filter(v => v > 0).length;
  const sorted = [...coins].sort((a, b) => (b.price_change_percentage_7d_in_currency || 0) - (a.price_change_percentage_7d_in_currency || 0));
  return {
    key: sec.key || '', label: sec.label, coins,
    mc, share: totalMc ? 100 * mc / totalMc : 0,
    flow7: totalMc ? 100 * (mc - mc7) / totalMc : 0,
    flow30: totalMc ? 100 * (mc - mc30) / totalMc : 0,
    breadth: coins.length ? gainers / coins.length : 0,
    gainers, n: coins.length,
    med7: median(ch7), med30: median(ch30),
    topGainer: sorted[0] || null, topLoser: sorted[sorted.length - 1] || null,
  };
}

function addMomentum(stats) {
  const z = arr => {
    const m = sum(arr) / arr.length;
    const sd = Math.sqrt(sum(arr.map(v => (v - m) ** 2)) / arr.length) || 1;
    return arr.map(v => (v - m) / sd);
  };
  const z7 = z(stats.map(s => s.flow7));
  const z30 = z(stats.map(s => s.flow30));
  const zm = z(stats.map(s => s.med7));
  const comp = stats.map((s, i) => 0.5 * z7[i] + 0.3 * z30[i] + 0.2 * zm[i]);
  const order = comp.map((c, i) => [c, i]).sort((a, b) => a[0] - b[0]);
  order.forEach(([c, i], rank) => { stats[i].momentum = Math.round(100 * rank / (stats.length - 1)); });
  stats.forEach(s => {
    // Verdict blends the relative rank with the absolute flow: a sector is
    // "rotating in" if it gains share, or is essentially flat while leading
    // the pack; "rotating out" if it bleeds share and ranks near the bottom.
    s.verdict = (s.flow7 > 0 || (s.momentum >= 70 && s.flow7 >= -0.01)) ? 'IN'
      : (s.flow7 <= -0.05 && s.momentum <= 40) ? 'OUT' : 'FLAT';
    s.divergence = s.breadth >= 0.5 && s.flow7 < 0;
  });
  return stats;
}

/* ---------------- rendering ---------------- */
function renderTicker(d, stats) {
  const g = (d.global && d.global.data) || {};
  const sol = d.solPrice && d.solPrice.solana;
  // Fallback: derive SOL price from the 30d chart when the price endpoint is absent (snapshot mode).
  let solUsd = sol ? sol.usd : null, solChg = sol ? sol.usd_24h_change : null;
  const prices = (d.solChart && d.solChart.prices) || [];
  if (solUsd == null && prices.length > 1) {
    solUsd = prices[prices.length - 1][1];
    const dayAgo = prices.filter(p => p[0] >= prices[prices.length - 1][0] - 24 * 3600 * 1000);
    if (dayAgo.length) solChg = 100 * (solUsd - dayAgo[0][1]) / dayAgo[0][1];
  }
  $('#tSol').textContent = solUsd != null ? fmtPrice(solUsd) : '—';
  $('#tSolChg').textContent = fmtPct(solChg);
  $('#tSolChg').className = 'd ' + cls(solChg);
  $('#tMc').textContent = fmtMoney(g.total_market_cap && g.total_market_cap.usd);
  $('#tVol').textContent = fmtMoney(g.total_volume && g.total_volume.usd);
  $('#tBtcDom').textContent = g.market_cap_percentage && g.market_cap_percentage.btc != null ? g.market_cap_percentage.btc.toFixed(1) + '%' : '—';
  $('#tEthDom').textContent = g.market_cap_percentage && g.market_cap_percentage.eth != null ? g.market_cap_percentage.eth.toFixed(1) + '%' : '—';
  $('#tActive').textContent = g.active_cryptocurrencies ? g.active_cryptocurrencies.toLocaleString('en-US') : '—';
}

function renderHero(stats, d) {
  const byFlow7 = [...stats].sort((a, b) => b.flow7 - a.flow7);
  const byFlow30 = [...stats].sort((a, b) => b.flow30 - a.flow30);
  const top = byFlow7[0], bottom = byFlow7[byFlow7.length - 1];
  const top30 = byFlow30[byFlow30.length - 1];
  const gainers = stats.filter(s => s.flow7 > 0);
  let h;
  if (gainers.length === 0) {
    h = `No narrative gained share this week — <b>${esc(top.label)}</b> lost the least (${fmtFlow(top.flow7)} pts). The money is sitting in the majors, not rotating between stories.`;
  } else if (gainers.length === 1) {
    h = `<b>${esc(top.label)}</b> is the <b>only narrative gaining share</b> this week (${fmtFlow(top.flow7)} pts) — while ${esc(bottom.label)} bled the most (${fmtFlow(bottom.flow7)} pts).`;
  } else {
    h = `<b>${esc(top.label)}</b> leads the rotation at ${fmtFlow(top.flow7)} share-points this week, with ${gainers.length} of ${stats.length} narratives gaining. ${esc(bottom.label)} is losing the most (${fmtFlow(bottom.flow7)} pts).`;
  }
  $('#heroInsight').innerHTML = h;
  $('#heroSub').textContent =
    `Over 30 days the biggest drain is ${top30.label} (${fmtFlow(top30.flow30)} share-points). ` +
    `Breadth is thinnest in ${[...stats].sort((a, b) => a.breadth - b.breadth)[0].label} ` +
    `(${( [...stats].sort((a, b) => a.breadth - b.breadth)[0].breadth * 100).toFixed(0)}% of its top coins up this week) ` +
    `and broadest in ${[...stats].sort((a, b) => b.breadth - a.breadth)[0].label}.`;
}

function renderScoreboard(stats) {
  const body = $('#scoreBody');
  const sorted = [...stats].sort((a, b) => b.momentum - a.momentum);
  body.innerHTML = sorted.map(s => {
    const pill = s.verdict === 'IN' ? '<span class="pill in">ROTATING IN</span>'
      : s.verdict === 'OUT' ? '<span class="pill out">ROTATING OUT</span>'
      : '<span class="pill flat">DRIFTING</span>';
    const div = s.divergence ? ' <span title="Most coins rising, but the sector still loses share — narrow leadership">⚠ breadth divergence</span>' : '';
    return `<tr data-key="${esc(s.key)}">
      <td class="name">${esc(s.label)}${div}</td>
      <td>${fmtMoney(s.mc)}</td>
      <td>${s.share.toFixed(3)}%</td>
      <td class="${cls(s.flow7)}">${fmtFlow(s.flow7)}</td>
      <td class="${cls(s.flow30)}">${fmtFlow(s.flow30)}</td>
      <td>${s.gainers}/${s.n}</td>
      <td class="${cls(s.med7)}">${fmtPct(s.med7)}</td>
      <td><div class="meter"><i style="width:${s.momentum}%"></i></div>${s.momentum}</td>
      <td>${pill}</td></tr>`;
  }).join('');
  body.querySelectorAll('tr').forEach(tr => tr.addEventListener('click', () => selectSector(tr.dataset.key)));
}

function drawRadar(stats) {
  const cv = $('#radarCanvas');
  const ctx = cv.getContext('2d');
  const W = cv.width, H = cv.height, pad = 70;
  ctx.clearRect(0, 0, W, H);
  const xs = stats.map(s => s.flow7), ys = stats.map(s => s.flow30);
  let x0 = Math.min(...xs, 0), x1 = Math.max(...xs, 0);
  let y0 = Math.min(...ys, 0), y1 = Math.max(...ys, 0);
  const padX = (x1 - x0) * 0.15 || 0.05, padY = (y1 - y0) * 0.15 || 0.05;
  x0 -= padX; x1 += padX; y0 -= padY; y1 += padY;
  const X = v => pad + ((v - x0) / (x1 - x0)) * (W - 2 * pad);
  const Y = v => H - pad - ((v - y0) / (y1 - y0)) * (H - 2 * pad);
  // grid
  ctx.strokeStyle = '#1a2230'; ctx.lineWidth = 1;
  for (let i = 0; i <= 4; i++) {
    const gx = pad + (i / 4) * (W - 2 * pad), gy = pad + (i / 4) * (H - 2 * pad);
    ctx.beginPath(); ctx.moveTo(gx, pad); ctx.lineTo(gx, H - pad); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(pad, gy); ctx.lineTo(W - pad, gy); ctx.stroke();
  }
  // zero lines
  ctx.strokeStyle = '#2a3648'; ctx.lineWidth = 1.5;
  if (x0 < 0 && x1 > 0) { ctx.beginPath(); ctx.moveTo(X(0), pad); ctx.lineTo(X(0), H - pad); ctx.stroke(); }
  if (y0 < 0 && y1 > 0) { ctx.beginPath(); ctx.moveTo(pad, Y(0)); ctx.lineTo(W - pad, Y(0)); ctx.stroke(); }
  // quadrant labels
  ctx.fillStyle = '#5c6b80'; ctx.font = '600 12px ui-monospace, monospace';
  ctx.fillText('ROTATING IN →', W - pad - 130, pad + 18);
  ctx.fillText('← FADING', pad + 8, pad + 18);
  ctx.fillText('7d flow (share-pts) →', W / 2 - 70, H - 18);
  ctx.save(); ctx.translate(16, H / 2); ctx.rotate(-Math.PI / 2); ctx.fillText('30d flow (share-pts) →', -70, 0); ctx.restore();
  // bubbles
  const maxMc = Math.max(...stats.map(s => s.mc));
  const sorted = [...stats].sort((a, b) => a.mc - b.mc);
  const placed = []; // placed label boxes, for de-collision
  for (const s of sorted) {
    const r = 14 + 34 * Math.sqrt(s.mc / maxMc);
    const cx = X(s.flow7), cy = Y(s.flow30);
    const col = s.verdict === 'IN' ? 'rgba(20,241,149,0.85)' : s.verdict === 'OUT' ? 'rgba(255,92,122,0.85)' : 'rgba(125,142,163,0.85)';
    ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.fillStyle = col; ctx.globalAlpha = 0.28; ctx.fill();
    ctx.globalAlpha = 1; ctx.strokeStyle = col; ctx.lineWidth = 1.5; ctx.stroke();
    // label with simple de-collision: try above, then below, then further down
    ctx.font = '700 13px -apple-system, sans-serif';
    const tw = ctx.measureText(s.label).width;
    let lx = cx - tw / 2, ly = cy - r - 8, tries = 0;
    const collides = (x, y) => placed.some(b => Math.abs(y - b.y) < 15 && x < b.x + b.w + 6 && x + tw > b.x - 6);
    while (collides(lx, ly) && tries < 4) {
      tries++;
      ly = tries % 2 === 1 ? cy + r + 16 : cy - r - 8 - tries * 15;
    }
    if (tries > 0) { // leader line from label to bubble
      ctx.strokeStyle = 'rgba(139,152,169,0.6)'; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(lx + tw / 2, ly + (ly < cy ? 12 : -4)); ctx.lineTo(cx, cy + (ly < cy ? -r : r)); ctx.stroke();
    }
    ctx.fillStyle = '#e6edf3'; ctx.textAlign = 'left';
    ctx.fillText(s.label, lx, ly);
    placed.push({ x: lx, y: ly, w: tw });
  }
}

function selectSector(key) {
  const s = window._stats.find(x => x.key === key);
  if (!s) return;
  document.querySelectorAll('#scoreBody tr').forEach(tr => tr.classList.toggle('selected', tr.dataset.key === key));
  $('#ddTitle').textContent = s.label;
  $('#ddSub').textContent = `${s.label} — ${fmtMoney(s.mc)} market cap, ${s.share.toFixed(3)}% of the total market. ` +
    `Flow: ${fmtFlow(s.flow7)} pts (7d), ${fmtFlow(s.flow30)} pts (30d). Breadth: ${s.gainers}/${s.n} coins up this week.`;
  $('#ddStats').innerHTML = [
    ['Market cap', fmtMoney(s.mc)],
    ['Share', s.share.toFixed(3) + '%'],
    ['7d flow', fmtFlow(s.flow7) + ' pts'],
    ['30d flow', fmtFlow(s.flow30) + ' pts'],
    ['Breadth', `${s.gainers}/${s.n}`],
    ['Momentum', s.momentum + ' / 100'],
  ].map(([k, v]) => `<div class="stat"><div class="k">${k}</div><div class="v">${v}</div></div>`).join('');
  const top = [...s.coins].sort((a, b) => (b.market_cap || 0) - (a.market_cap || 0)).slice(0, 10);
  $('#ddBody').innerHTML = top.map((c, i) => {
    const p7 = c.price_change_percentage_7d_in_currency;
    const sp = c.sparkline_in_7d && c.sparkline_in_7d.price;
    return `<tr><td>${i + 1}</td>
      <td class="name">${esc(c.name)} <small>${esc((c.symbol || '').toUpperCase())}</small></td>
      <td>${fmtPrice(c.current_price)}</td>
      <td class="${cls(p7)}">${fmtPct(p7)}</td>
      <td class="${cls(c.price_change_percentage_30d_in_currency)}">${fmtPct(c.price_change_percentage_30d_in_currency)}</td>
      <td>${fmtMoney(c.market_cap)}</td>
      <td>${fmtMoney(c.total_volume)}</td>
      <td>${sparkSVG(sp, 110, 30, (p7 || 0) >= 0)}</td></tr>`;
  }).join('');
}

function renderSolana(d) {
  // trending pools
  const pools = ((d.onchain && d.onchain.data) || []).slice(0, 10);
  const included = {};
  ((d.onchain && d.onchain.included) || []).forEach(t => { included[t.id] = t.attributes; });
  $('#poolBody').innerHTML = pools.length ? pools.map(p => {
    const a = p.attributes || {};
    const rel = p.relationships && p.relationships.base_token && p.relationships.base_token.data;
    const tok = rel ? included[rel.id] : null;
    const chg = a.price_change_percentage && a.price_change_percentage.h24 != null ? parseFloat(a.price_change_percentage.h24) : null;
    const vol = a.volume_usd && a.volume_usd.h24 != null ? parseFloat(a.volume_usd.h24) : null;
    return `<tr><td class="name">${esc(a.name || '—')}<small>${tok ? esc(tok.symbol || '') : ''} · ${esc((p.id || '').split('_')[0])}</small></td>
      <td>${fmtPrice(parseFloat(a.base_token_price_usd))}</td>
      <td class="${cls(chg)}">${fmtPct(chg)}</td>
      <td>${fmtMoney(parseFloat(a.fdv_usd))}</td>
      <td>${fmtMoney(vol)}</td></tr>`;
  }).join('') : '<tr><td colspan="5" class="loading-cell">No pool data available.</td></tr>';
  // ecosystem — live mode: from the one markets call; snapshot mode: stored list
  let eco = [];
  if (d.allCoins) {
    const byId = {};
    d.allCoins.forEach(c => { byId[c.id] = c; });
    eco = ECO_IDS.map(id => byId[id]).filter(Boolean);
  } else {
    eco = (d.solanaEco || []).slice(0, 8);
  }
  $('#ecoBody').innerHTML = eco.length ? eco.map(c => `<tr>
    <td class="name">${esc(c.name)} <small>${esc((c.symbol || '').toUpperCase())}</small></td>
    <td>${fmtPrice(c.current_price)}</td>
    <td class="${cls(c.price_change_percentage_7d_in_currency)}">${fmtPct(c.price_change_percentage_7d_in_currency)}</td>
    <td>${fmtMoney(c.market_cap)}</td></tr>`).join('')
    : '<tr><td colspan="4" class="loading-cell">No ecosystem data available.</td></tr>';
  // SOL chart
  const prices = (d.solChart && d.solChart.prices) || [];
  const cv = $('#solChart');
  const ctx = cv.getContext('2d');
  ctx.clearRect(0, 0, cv.width, cv.height);
  if (prices.length > 1) {
    const vals = prices.map(p => p[1]);
    const min = Math.min(...vals), max = Math.max(...vals);
    const span = (max - min) || 1;
    const X = i => 10 + (i / (prices.length - 1)) * (cv.width - 20);
    const Y = v => 10 + (1 - (v - min) / span) * (cv.height - 40);
    const grad = ctx.createLinearGradient(0, 0, 0, cv.height);
    grad.addColorStop(0, 'rgba(153,69,255,0.35)'); grad.addColorStop(1, 'rgba(153,69,255,0)');
    ctx.beginPath(); ctx.moveTo(X(0), Y(vals[0]));
    vals.forEach((v, i) => ctx.lineTo(X(i), Y(v)));
    ctx.lineTo(X(vals.length - 1), cv.height - 20); ctx.lineTo(X(0), cv.height - 20); ctx.closePath();
    ctx.fillStyle = grad; ctx.fill();
    ctx.beginPath(); ctx.moveTo(X(0), Y(vals[0]));
    vals.forEach((v, i) => ctx.lineTo(X(i), Y(v)));
    ctx.strokeStyle = '#9945ff'; ctx.lineWidth = 2; ctx.stroke();
    const last = vals[vals.length - 1], first = vals[0];
    const chg = 100 * (last - first) / first;
    $('#solStats').innerHTML = [
      ['SOL now', fmtPrice(last)],
      ['30d change', fmtPct(chg)],
      ['30d high', fmtPrice(max)],
      ['30d low', fmtPrice(min)],
    ].map(([k, v]) => `<div class="stat"><div class="k">${k}</div><div class="v ${k.includes('change') ? cls(chg) : ''}">${v}</div></div>`).join('');
  }
  // trending
  const coins = ((d.trending && d.trending.coins) || []).slice(0, 7);
  $('#trendingList').innerHTML = coins.length ? coins.map((c, i) => {
    const it = c.item || {};
    const data = it.data || {};
    const p = data.price;
    const chg = data.price_change_percentage_24h && data.price_change_percentage_24h.usd;
    return `<div class="trend"><span class="rk">${i + 1}</span>
      ${it.thumb ? `<img src="${esc(it.thumb)}" alt="" onerror="this.style.display='none'">` : ''}
      <span class="nm">${esc(it.name || '')}</span><span class="sy">${esc((it.symbol || '').toUpperCase())}</span>
      <span class="pr">${p != null ? fmtPrice(p) : ''}</span>
      <span class="${cls(chg)}">${fmtPct(chg)}</span></div>`;
  }).join('') : '<p class="hint">No trending data.</p>';
}

function renderNote(stats, d) {
  const byFlow7 = [...stats].sort((a, b) => b.flow7 - a.flow7);
  const byFlow30 = [...stats].sort((a, b) => b.flow30 - a.flow30);
  const byBreadth = [...stats].sort((a, b) => b.breadth - a.breadth);
  const g = (d.global && d.global.data) || {};
  const date = new Date(d.capturedAt || Date.now());
  const dateStr = date.toLocaleDateString('en-US', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' });
  const top = byFlow7[0], bottom = byFlow7[byFlow7.length - 1];
  const top30 = byFlow30[byFlow30.length - 1];
  const broad = byBreadth[0], narrow = byBreadth[byBreadth.length - 1];
  const sol = d.solPrice && d.solPrice.solana;
  let solUsd = sol ? sol.usd : null, solChg = sol ? sol.usd_24h_change : null;
  const solPrices = (d.solChart && d.solChart.prices) || [];
  if (solUsd == null && solPrices.length > 1) {
    solUsd = solPrices[solPrices.length - 1][1];
    const dayAgo = solPrices.filter(p => p[0] >= solPrices[solPrices.length - 1][0] - 24 * 3600 * 1000);
    if (dayAgo.length) solChg = 100 * (solUsd - dayAgo[0][1]) / dayAgo[0][1];
  }
  const pools = ((d.onchain && d.onchain.data) || []);
  const poolName = pools.length && pools[0].attributes ? pools[0].attributes.name : null;
  const fmt = (s, good) => `<span class="${good ? 'n-green' : 'n-red'}">${esc(s)}</span>`;
  $('#weeklyNote').innerHTML = `
    <p><strong>Rotation Radar — week of ${esc(dateStr)}.</strong> The total crypto market stands at ${fmtMoney(g.total_market_cap && g.total_market_cap.usd)} with Bitcoin at ${g.market_cap_percentage ? g.market_cap_percentage.btc.toFixed(1) + '%' : '—'} dominance. Solana trades at ${solUsd != null ? fmtPrice(solUsd) : '—'} (${fmtPct(solChg)} in 24h).</p>
    <p>This week the money is ${top.flow7 > 0 ? `rotating toward <strong>${esc(top.label)}</strong>, up ${fmt(fmtFlow(top.flow7) + ' share-points', true)}` : `not rotating into any narrative — even the best sector, <strong>${esc(top.label)}</strong>, lost ${fmt(fmtFlow(top.flow7) + ' share-points', false)}`}. The heaviest outflow is <strong>${esc(bottom.label)}</strong> at ${fmt(fmtFlow(bottom.flow7) + ' share-points', false)} over seven days. Over thirty days the drain is worst in <strong>${esc(top30.label)}</strong> (${fmt(fmtFlow(top30.flow30) + ' share-points', false)}).</p>
    <p>Breadth tells the second half of the story. <strong>${esc(broad.label)}</strong> is the broadest sector — ${broad.gainers} of its top ${broad.n} coins are up this week — while <strong>${esc(narrow.label)}</strong> is the narrowest at ${narrow.gainers}/${narrow.n}. ${broad.divergence ? `Note the divergence: ${broad.label} is broad but still losing share, so its rally is carried by smaller names while the heavyweights lag.` : `Breadth and flow agree in ${broad.label}, which is the healthier kind of rotation.`}</p>
    <p>On Solana itself, the most-trending DEX pool right now is <strong>${esc(poolName || '—')}</strong>. For builders, the signal is clear: the narratives gaining share are where attention — and liquidity — is already moving. The rest is noise until the flows say otherwise.</p>
    <p><em>This note is generated deterministically from the live numbers above on every refresh. No opinions, no predictions — only what the data says.</em></p>`;
}

/* ---------------- boot ---------------- */
async function boot() {
  let data;
  try {
    data = await loadData();
  } catch (e) {
    $('#loadMsg').textContent = 'Could not load data from CoinGecko or the snapshot. Please check your connection and refresh.';
    return;
  }
  const totalMc = (data.global && data.global.data && data.global.data.total_market_cap && data.global.data.total_market_cap.usd) || 0;
  const stats = addMomentum(SECTORS.map(s => sectorStats({ ...s, ...(data.sectors[s.key] || {}) }, totalMc)));
  window._stats = stats;
  renderTicker(data, stats);
  renderHero(stats, data);
  renderScoreboard(stats);
  drawRadar(stats);
  selectSector([...stats].sort((a, b) => b.momentum - a.momentum)[0].key);
  renderSolana(data);
  renderNote(stats, data);
  const when = new Date(data.capturedAt || Date.now());
  $('#updatedAt').textContent = 'Updated ' + when.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' }) + ' UTC';
  const badge = $('#modeBadge');
  if (data.source === 'snapshot') {
    badge.textContent = '◐ SNAPSHOT ' + when.toLocaleDateString('en-GB', { day: '2-digit', month: 'short' });
    badge.className = 'badge snapshot';
  } else if (data.source === 'mixed') {
    badge.textContent = '◐ LIVE + SNAPSHOT';
    badge.className = 'badge snapshot';
    badge.title = 'Most sections are live; the pieces the API refused came from the captured snapshot (' + (data.snapshotAt || 'build time') + ').';
  } else {
    badge.textContent = '● LIVE DATA';
    badge.className = 'badge live';
  }
  document.getElementById('loadBar').classList.add('done');
  window.addEventListener('resize', () => drawRadar(window._stats));
}

document.getElementById('refreshBtn').addEventListener('click', () => {
  try { localStorage.removeItem(CACHE_KEY); } catch (e) {}
  location.reload();
});

boot();
