# Rotation Radar — Where Solana money moves

A narrative rotation tracker for Solana: which crypto narratives are gaining and
losing market share, measured live from CoinGecko data. Built for the
**CoinGecko Long Tail hackathon, Analytics track** (Dec 2026).

**Live demo:** _(deploy to GitHub Pages — see SUBMIT.md)_

## What it does

Most crypto dashboards show prices. Rotation Radar shows **flows**: every
narrative sector measured as a share of the total crypto market, and how many
share-points each sector gained or lost over 7 and 30 days. A sector gains
share when it falls less — or rises more — than the market as a whole. That
is the money moving.

- **Rotation scoreboard** — 11 narratives (AI, DeFi, DePIN, RWA, Memes, Solana
  Memes, Gaming, DEX, AI Agents, Prediction Markets, Tokenized Stocks) with
  market cap, share, 7d/30d flow, breadth (how many of the top 10 coins are
  up), median 7d move, a relative momentum score (0–100) and a verdict.
- **Rotation radar** — bubble chart: right = gaining share over 7 days,
  up = gaining share over 30 days, size = market cap.
- **Sector deep dive** — click any sector: top 10 coins with sparklines,
  biggest gainers/losers, breadth.
- **Solana onchain pulse** — live trending Solana DEX pools from CoinGecko's
  onchain API, the Solana ecosystem's top coins, SOL's 30-day chart, and
  trending coins.
- **The weekly note** — a data story auto-written from the numbers on every
  refresh. No opinions, only what the data says.

## How CoinGecko API is used

All data comes from the **CoinGecko public API v3, no API key**:

| Endpoint | Used for |
|---|---|
| `/global` | Total market cap, volume, BTC/ETH dominance |
| `/search/trending` | Trending coins |
| `/simple/price?ids=solana` | SOL price |
| `/coins/solana/market_chart` | SOL 30-day price path |
| `/onchain/networks/solana/trending_pools` | Live Solana DEX pools |
| `/coins/markets?ids=…` | All 104 sector coins in **one** call |

Six calls per refresh in total, deliberately inside the free API's rate limit
(~6 calls/minute). Responses are cached in the browser for 10 minutes. If the
live API is unreachable or rate-limited, the app falls back — per section,
not all-or-nothing — to a real snapshot captured at build time, clearly
labelled with its capture time. Never fabricated data.

Methodology (also in the app, section 06): a coin's market cap 7/30 days ago
is estimated as `mc_now / (1 + price_change)` — assuming circulating supply
was roughly constant over the window. Sector market caps are the sum of the
sector's top 10 coins; membership is fixed from the CoinGecko category
ranking at build time and listed in `app.js` (`SECTOR_IDS`). The momentum
score is a relative rank across sectors, designed to stay meaningful in any
market regime.

## How Solana is used

- The Solana onchain pulse reads **live Solana DEX pools** from CoinGecko's
  onchain API (network id `solana`).
- Solana narratives are first-class sectors: Solana Memes, Tokenized Stocks
  on Solana (xStocks), and the Solana ecosystem board.
- SOL's own price and 30-day path anchor the market overview.

## Run it

No build step, no keys, no backend. Static files only.

```bash
# any static server, e.g.
python3 -m http.server 8000
# then open http://localhost:8000
```

Or open `index.html` directly — everything works except the snapshot fallback
fetch, which needs http(s) (live API mode works either way).

## Screenshots

![Rotation scoreboard](screenshots/01-scoreboard.png)
![Rotation radar](screenshots/02-radar.png)
![Sector deep dive](screenshots/03-deepdive.png)
![Solana onchain pulse](screenshots/04-solana-pulse.png)

## Attribution

Market data provided by [CoinGecko](https://www.coingecko.com/). Built December
2026 for the CoinGecko Long Tail hackathon. Not financial advice.
