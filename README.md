# Longtail Sentry — Solana token due-diligence agent

**An agent that investigates any Solana token and writes a due-diligence memo in
which every figure is traceable to live data — ending in a scored verdict.**

Built for the [CoinGecko × Superteam Long Tail hackathon](https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data)
(AI Agents track, 1–15 Dec 2026).

## The problem

Every Solana buyer asks the same question before aping a long-tail token:
*"is this safe?"* The usual answers are vibes, screenshots, and influencer
tweets. Longtail Sentry answers with evidence: it gathers live market data,
onchain pool data, security data and holder data, checks them against each
other, and writes a short memo with a verdict — **PASS / CAUTION / HIGH RISK** —
where every number cites its source.

## Try it

```bash
# no install, no keys — Python 3.10+ standard library only
python3 cli.py investigate BONK
python3 cli.py investigate NbZ2xKnwN2L83YEw73PKwXjxxnZKZyjgcL7GceJpump
python3 cli.py wallet <solana-wallet-address>

# or the web UI
python3 server.py
# open http://127.0.0.1:8000
```

A full investigation takes ~40–80s (polite rate limits on the free APIs) and
prints a memo like this:

```
Verdict: PASS — 86/100. No material red flag found.
Key numbers: price, 24h/7d/30d change, market cap, FDV, volume,
liquidity, holders, top-10 share, pool age, RugCheck score — each with source.
Red flags / Concerns / What looks good / Context / Comparables / Sources.
```

## What the agent checks

| Check | Source | Why it matters |
|---|---|---|
| Price, market cap, FDV, volume, 24h/7d/30d moves | CoinGecko API | is the market real and liquid? |
| 30-day price history, drawdown from high | CoinGecko API | momentum and crash risk |
| Pool liquidity, price action, buy/sell flow | GeckoTerminal (CoinGecko onchain) | can you exit? who is selling? |
| Token security score, named risks, LP lock | RugCheck | classic rug-pull flags |
| Mint / freeze authority live or renounced | RugCheck + Solana RPC | can supply be inflated / funds frozen? |
| Top-10 holder concentration | RugCheck + Solana RPC | can a few wallets dump on you? |
| Pool age, first-traded date | GeckoTerminal | new token vs dormant token |
| Same-category comparables | CoinGecko API | is it cheap/expensive vs peers? |
| Wallet holdings + value | Solana RPC + GeckoTerminal | what is this wallet actually holding? |

**Verdict math (transparent, in `sentry/investigate.py`):** score starts at 100;
a live mint authority costs 25, a live freeze authority 15, a RugCheck Danger
band 25, top-10 share over 50% costs 15, liquidity under $1,000 costs 12, and
so on. 80+ = PASS, 55–79 = CAUTION, under 55 = HIGH RISK. The memo lists
every deduction as a flag with its evidence — nothing is a black box.

**A note on RugCheck scores:** lower is safer (Good < 1,000 raw). But a
brand-new token can score ~1 simply because nothing risky is observable
*yet* — so the agent never trusts that score alone; pool age and liquidity
are separate signals.

## How CoinGecko API is used

CoinGecko data is the core of the product — every market figure in the memo
comes from it:

- **CoinGecko REST (`api.coingecko.com/api/v3`, public, no key):** coin search
  and resolution, full coin detail (price, market cap, FDV, volume, supply,
  categories, links, community), 30-day market charts, trending, and
  same-category markets for comparables.
- **GeckoTerminal (`api.geckoterminal.com/api/v2`, public, no key):**
  CoinGecko's onchain product — Solana token info, pools (liquidity, price
  action, buy/sell transactions), and recent trades.
- **Optional upgrade:** if `COINGECKO_API_KEY` is set (e.g. the complimentary
  Analyst key for hackathon builders), the agent can use the keyed Pro
  endpoints / MCP server for deeper data. The agent works fully without it.

Data is attributed wherever it is shown, following the
[CoinGecko attribution guide](https://brand.coingecko.com): "Data by CoinGecko API".

## How Solana is used

- **Solana onchain data is a first-class source, not a label:** holder
  concentration from `getTokenLargestAccounts`, mint/freeze authority parsed
  from the mint account (`getAccountInfo`), token supply, and wallet holdings
  from `getTokenAccountsByOwner` — all read live from Solana JSON-RPC
  (public endpoints, `SOLANA_RPC_URL` to pin your own).
- **The investigation is Solana-native:** the input is a Solana mint address
  or a token traded on Solana pools; the security model (authorities, LP lock,
  holder concentration) is the Solana token model.
- Public RPC endpoints are shared and rate-limited, so every RPC call degrades
  gracefully: if RPC is unreachable, the memo says so and leans on RugCheck /
  GeckoTerminal for the same facts instead of failing.

## Optional: LLM "Analyst take"

By default the agent is deterministic — the investigation plan is fixed and
the memo is rendered from the evidence. If you set `LLM_BASE_URL`,
`LLM_API_KEY` and `LLM_MODEL` (any OpenAI-compatible endpoint — OpenRouter,
Groq, Gemini-compatible, vAPI Router, …), the agent also asks the LLM to
write a short "Analyst take" in prose.

**The guard:** the LLM never produces numbers. It only writes prose from the
evidence, and before its paragraph reaches the memo it is checked: any
$-figure or percentage not present (within 2%) in the evidence is rejected
and the paragraph is dropped. Every figure in the memo comes from the
deterministic pipeline. See `sentry/llm.py`.

```bash
cp .env.example .env   # fill in your endpoint + key, never commit .env
python3 cli.py investigate BONK --llm
```

## Project layout

```
cli.py                 CLI: investigate / wallet
server.py              web UI + JSON/SSE API (stdlib only)
sentry/
  coingecko.py         CoinGecko public REST client
  geckoterminal.py     GeckoTerminal onchain REST client
  rugcheck.py          RugCheck risk-report client
  solana.py            Solana JSON-RPC (holders, mint authority, wallets)
  investigate.py       pipeline: resolve -> gather -> signals -> verdict
  memo.py              memo renderer (Markdown + HTML, with sources)
  llm.py               optional OpenAI-compatible LLM driver + number guard
  wallet.py            wallet holdings report
  http.py              polite HTTP client (UA, retries, TTL cache)
  util.py              formatting helpers
web/index.html         single-page UI (vanilla JS)
tests/test_live.py      live smoke tests (real APIs, real tokens)
docs/
  VIDEO_SCRIPT.md      3-minute demo script + storyboard
  SUBMIT.md            submission checklist + steps
```

## Tests

```bash
python3 tests/test_live.py
```

Runs real investigations against the live APIs (BONK, a fresh mint, an invalid
query, wallet mode) and asserts: live numbers present, verdicts computed,
sources cited, no invented figures.

## Screenshots

![Investigating BONK](docs/screenshots/bonk-ui.png)
![HIGH RISK memo for a fresh mint](docs/screenshots/caffeine-ui.png)
![Home screen](docs/screenshots/home-ui.png)

## Attribution

Data by [CoinGecko API](https://www.coingecko.com/en/api) and
[GeckoTerminal](https://www.geckoterminal.com/) (CoinGecko onchain),
security data by [RugCheck](https://rugcheck.xyz), holder data by
[Solana RPC](https://docs.solana.com/api/http).

Built 11–14 Dec 2026 for the CoinGecko × Superteam Long Tail hackathon.
Not financial advice — research only.
