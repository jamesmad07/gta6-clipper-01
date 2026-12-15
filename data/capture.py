#!/usr/bin/env python3
"""Capture a real CoinGecko snapshot for Rotation Radar fallback data.
Uses only the free public API (no key). Saves data/snapshot.json.
Also prints the computed rotation table to sanity-check methodology.
"""
import json, time, urllib.request, urllib.error
from datetime import datetime, timezone

BASE = "https://api.coingecko.com/api/v3"
SECTORS = [
    ("ai", "artificial-intelligence", "AI"),
    ("defi", "decentralized-finance-defi", "DeFi"),
    ("depin", "depin", "DePIN"),
    ("rwa", "real-world-assets-rwa", "RWA"),
    ("meme", "meme-token", "Memes"),
    ("solmeme", "solana-meme-coins", "Solana Memes"),
    ("gaming", "gaming", "Gaming"),
    ("dex", "decentralized-exchange", "DEX"),
    ("aiagents", "ai-agents", "AI Agents"),
    ("prediction", "prediction-markets", "Prediction Mkts"),
    ("tokstock", "tokenized-stock", "Tokenized Stocks"),
]

def get(path):
    req = urllib.request.Request(BASE + path, headers={"Accept": "application/json", "User-Agent": "RotationRadar/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, path, e.read()[:200])
        return None

snap = {"captured_at": datetime.now(timezone.utc).isoformat(), "source": "CoinGecko public API v3 (no key)"}

snap["global"] = get("/global")
time.sleep(0.4)
snap["trending"] = get("/search/trending")
time.sleep(0.4)
snap["sol_chart"] = get("/coins/solana/market_chart?vs_currency=usd&days=30")
time.sleep(0.4)
snap["solana_eco"] = get("/coins/markets?vs_currency=usd&category=solana-ecosystem&order=market_cap_desc&per_page=12&page=1&sparkline=true&price_change_percentage=7d%2C30d")
time.sleep(0.4)
snap["onchain_trending"] = get("/onchain/networks/solana/trending_pools?include=base_token&page=1")
time.sleep(0.4)

sectors = {}
for key, cat, label in SECTORS:
    d = get(f"/coins/markets?vs_currency=usd&category={cat}&order=market_cap_desc&per_page=25&page=1&sparkline=true&price_change_percentage=7d%2C30d")
    sectors[key] = {"id": cat, "label": label, "coins": d or []}
    time.sleep(0.6)
snap["sectors"] = sectors

with open("snapshot.json", "w") as f:
    json.dump(snap, f)

# --- sanity check: rotation table ---
total_mc = (snap["global"] or {}).get("data", {}).get("total_market_cap", {}).get("usd")
print("total MC (global):", total_mc)
print(f"{'sector':14s} {'MC now':>10s} {'share%':>7s} {'share7d%':>8s} {'d7pp':>7s} {'d30pp':>7s} {'breadth':>7s} {'med7d':>7s}")
for key, s in sectors.items():
    coins = s["coins"]
    if not coins:
        print(f"{s['label']:14s} NO DATA"); continue
    mc_now = sum(c.get("market_cap") or 0 for c in coins)
    def mc_ago(pct_field):
        # MC 7d/30d ago estimated from price change (supply ~constant over the
        # window); disclosed in the app Methodology section.
        tot = 0
        for c in coins:
            mc = c.get("market_cap") or 0
            pct = c.get(pct_field)
            if pct is None:
                continue
            tot += mc / (1 + pct / 100.0)
        return tot
    mc7 = mc_ago("price_change_percentage_7d_in_currency")
    mc30 = mc_ago("price_change_percentage_30d_in_currency")
    share = 100 * mc_now / total_mc if total_mc else 0
    share7 = 100 * mc7 / (total_mc / (1 + 0)) if total_mc else 0  # approx: denominator kept constant
    d7 = share - share7
    d30 = share - 100 * mc30 / total_mc if total_mc else 0
    gainers = sum(1 for c in coins if (c.get("price_change_percentage_7d_in_currency") or 0) > 0)
    med = sorted(c.get("price_change_percentage_7d_in_currency") or 0 for c in coins)[len(coins)//2]
    print(f"{s['label']:14s} ${mc_now/1e9:>8.2f}B {share:>6.3f}% {share7:>7.3f}% {d7:>+6.3f} {d30:>+6.3f} {gainers}/{len(coins)} {med:>+6.1f}%")
print("snapshot.json bytes:", len(json.dumps(snap)))
