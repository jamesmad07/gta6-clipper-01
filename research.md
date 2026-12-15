# Research — Long Tail: AI Agents with CoinGecko Data (Superteam Earn)

Bounty: https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data
Track: hackathon, build window 1–15 Dec 2026. **Submit deadline: 15 Dec 2026, 23:59 UTC (= 16 Dec 06:59 WIB).**
Winners announced 22 Dec 2026. Prizes: 1st $3,000 USDC + 1-yr CoinGecko Lite API ($5,988 value);
2nd $2,000 + Lite; 3rd $1,250 + Lite; 4th/5th Analyst plan only (no cash). USDC only for top 3.

## Rules (verbatim essentials, read from listing 11 Dec 2026)

- Build agents that do REAL work with live market + onchain data: research, monitoring, decisions,
  actions on Solana. Best agents are grounded — every number traceable to data, never invented.
- Use CoinGecko MCP server, Agent Skill, SDKs **or plain REST**. (REST explicitly allowed.)
- Eligibility: individuals/teams worldwide (subject to CoinGecko regional rules); built during the
  hackathon; one project, one track; CoinGecko API data must be CORE; project must use Solana
  (Solana onchain data, or wallet connect / sign / pay / program). Never commit API keys.
  Leaked keys or fabricated results = out of the running.
- Submit: link to live app/demo (repo link if no UI), public GitHub repo, demo video ≤ 3 min
  (YouTube/Loom/X, viewable by anyone with link), README with setup steps + .env.example
  (no real keys), "How CoinGecko API is used" section, "How Solana is used" section,
  2–4 screenshots/GIFs, CoinGecko attribution wherever data is shown.
- NOT considered: slides/mock-ups/concept video without working build; mentions CoinGecko without
  meaningful use; template/starter/Builder-Kit recipe with a new skin; leaked keys, fabricated
  results, one project in several tracks.
- Judging (this track's lens: acts reliably on its own, answers grounded in data):
  1. Usefulness — real problem for a specific user; would someone use it next week?
  2. CoinGecko data at work — data drives the product, used well.
  3. Execution — works end to end, a judge can run it from the README.
  4. Solana integration — meaningful: onchain data, wallets, payments, programs, Actions/Blinks.
  5. Design and demo — clear UX, clear 3-minute story.
- FAQ: agent does NOT have to trade. Research/monitoring/reporting agents equally welcome.
- Complimentary Analyst key: claim via Tally form https://tally.so/r/4arjxO **by 12 Dec 23:59 UTC**
  (= 13 Dec 06:59 WIB). Fields: email, name, X handle (optional), Superteam Earn profile link,
  GitHub URL (optional), country (required). Key emailed, 500k calls / 500 RPM, free until 31 Dec,
  unlocks exclusive endpoints (onchain megafilter, Token Info incl. top holders, Coin Insights, WS).
  Access is for the hackathon project only; ends 31 Dec 2026.

## Reference builds (Builder Kit) — what NOT to copy

- Long Tail Builder Kit: https://faint-thicket-5vqq.here.now/index.html — one recipe per track.
- AI Agents recipe = "24/7 market agent" (continuous monitoring + posting). Kit warns explicitly:
  "A recipe with a new skin won't be considered for prizes."
- Our agent is a DIFFERENT product: on-demand due-diligence investigation + sourced memo + verdict,
  not a 24/7 monitor. No overlap with the recipe's job.

## Data sources — verified live from this VM (11 Dec 2026)

| Source | Status | Notes |
|---|---|---|
| `api.coingecko.com/api/v3` public REST (no key) | WORKS | ping OK; simple/price OK (SOL $57.22, -4.08% 24h); search/trending OK. Rate-limit conservatively (~1 req/2s, backoff on 429). |
| `api.coingecko.com/api/v3/onchain/...` (no key) | 401 | Onchain token endpoints REQUIRE an API key. Do not depend on them keyless. |
| CoinGecko keyless MCP `https://mcp.api.coingecko.com/mcp` | WORKS via curl --doh-url | initialize OK (server coingecko_coingecko_typescript_api v8.3.1). Exposes `search_docs` + `execute` (run TS against SDK client) — code-exec interface, awkward from Python. Cloudflare 1010 blocks bare Python urllib UA; needs browser UA + DoH-resolved IP on this VM. |
| CoinGecko Pro MCP `https://mcp.pro-api.coingecko.com/mcp` | key only | Full tool set; needs API key. Used only if COINGECKO_API_KEY set. |
| `api.geckoterminal.com/api/v2` (no key) | WORKS | Solana token info (price, FDV, mcap, volume h24, supply, top pools) + pools (liquidity via reserves, price changes m5/h1/h24, buys/sells). This is CoinGecko's onchain product — covers the onchain depth the keyed CoinGecko endpoints would give. |
| Solana public RPC `api.mainnet-beta.solana.com` (no key) | WORKS (via Python; shell-quoted curl failed on JSON quoting, not the RPC) | `getTokenLargestAccounts` (holder concentration, no key needed), `getAccountInfo` on mint (mint/freeze authority — renounced or not), `getTokenSupply`, `getTokenAccountsByOwner` (wallet holdings). Real Solana onchain reads. |

## Product decision — LONGTAIL SENTRY

**One sharp use-case (not a generic agent): a Solana token due-diligence agent.**
User gives a ticker or a Solana mint address; the agent investigates autonomously (multi-step,
every step calls live data) and writes a short memo in which EVERY figure is traceable to its
source, ending in a scored verdict (PASS / CAUTION / HIGH RISK) with the evidence for each flag.

Why this wins the rubric:
- Usefulness: the exact question every Solana buyer asks before aping a long-tail token
  ("is this safe?"), answered with evidence instead of vibes. Usable next week, every day.
- CoinGecko data at work: price/markets/history/trending/comparables from CoinGecko REST,
  onchain pools + liquidity + trades from GeckoTerminal (CoinGecko onchain), holder + authority
  data from Solana RPC. Data drives every line of the memo.
- Execution: Python 3 stdlib ONLY — zero pip installs, zero keys required. Judge runs
  `python3 server.py` and it works. Optional LLM mode via any OpenAI-compatible endpoint
  (env vars); without a key the deterministic engine still runs the full investigation.
- Solana integration: real onchain reads — holder concentration from `getTokenLargestAccounts`,
  mint/freeze authority parsed from the mint account, pool/liquidity data for Solana pools,
  wallet holdings via `getTokenAccountsByOwner`. Plus a second mode: paste a Solana wallet,
  get a live holdings report (prices + concentration flags).
- Design/demo: clean single-page web UI (ask → live step-by-step progress → memo with sourced
  figures) + CLI; 3-min video shows 2 real investigations (one legit token, one risky token)
  side by side.

Risk signals computed (all sourced, no invented numbers):
1. Liquidity depth vs FDV (thin liquidity = easy to dump / hard to exit).
2. Holder concentration — top-10 share from Solana RPC largest accounts.
3. Mint authority live vs renounced; freeze authority live vs renounced (mint account parse).
4. Pool age (hours/days since creation) + buy/sell imbalance (sell pressure).
5. Price action 24h / 7d / 30d + volatility; distance from ATH.
6. Volume/market-cap ratio + category comparables (is it cheap/expensive vs peers?).

## Architecture

- `sentry/coingecko.py` — public REST client (coins, markets, search, trending, market_chart,
  categories, global), disk cache, polite rate limit, 429 backoff.
- `sentry/geckoterminal.py` — onchain REST (Solana token, pools, trades).
- `sentry/solana.py` — Solana JSON-RPC (largest accounts, mint authority parse, token supply,
  wallet token accounts).
- `sentry/investigate.py` — deterministic pipeline: resolve → gather → signals → verdict → memo.
- `sentry/llm.py` — optional OpenAI-compatible LLM driver (intent parsing + memo prose).
  Backends: any OpenAI-compatible endpoint; tested against vAPI Router (0g/glm-5.3).
  No key = deterministic engine (full functionality, template memo).
- `sentry/memo.py` — memo renderer (Markdown + HTML) with per-figure source citations.
- `server.py` — stdlib HTTP server + JSON API + static UI. `cli.py` — CLI entry.
- `web/index.html` — single-page UI.
- `tests/test_live.py` — live smoke tests (real APIs, real tokens).

## Strategy to win

- Ship the most RUNNABLE entry: zero-install, zero-key, real data in under a minute.
  Most hackathon entries need keys/setup; ours runs from the README with one command.
- Demo the contrast: one healthy token (e.g. BONK/JUP) vs one thin/risky token — the verdict
  flips on evidence, proving the agent reasons from data, not from a script.
- Every number in the memo carries its source (endpoint + fetch time). No invented figures, ever.
- Build in public: progress post on X tagging @coingecko_api + @superteam (user posts from HP).
- Submit early (target 14 Dec) so the user has a full day of buffer before the 15 Dec 23:59 UTC
  deadline; video recorded from the finished build, not from a mock-up.

## Sources

- Listing (rules, prizes, rubric): https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data
- Access form (Analyst key, by 12 Dec 23:59 UTC): https://tally.so/r/4arjxO
- Builder Kit: https://faint-thicket-5vqq.here.now/index.html
- MCP server docs: https://docs.coingecko.com/ai-integration/mcp-server
- API docs: https://docs.coingecko.com/ (llms.txt index)
- Attribution guide: https://brand.coingecko.com
- GeckoTerminal API: https://api.geckoterminal.com/api/v2
- Solana JSON-RPC: https://docs.solana.com/api/http

## Verification log (11 Dec 2026, final)

- **SSE endpoint**: 8 steps stream, DONE `PASS 86`, memo_html 4066 chars, memo_md 2956 chars, errors [].
- **Full live suite** (`tests/test_live.py`): ALL PASSED — BONK PASS 86 (live price $1.86e-06, mcap $164.17M, holders 2,130,388, 8 sources, memo cites CoinGecko, no invented price); fresh mint HIGH RISK 32 (flags concentration); invalid input clean error, no verdict; wallet mode 20 holdings priced, total $87,572,207.26 (public whale wallet 51yZyDSnec4xnUv7XLRVYcDyV4x3wUtzrDcRaYbmQU5j — BONK top holder's owner; the RugCheck `address` field is the token account, `owner` is the wallet).
- **LLM mode**: tested via vAPI Router (0g/glm-5.3); Analyst take grounded, number-guard passed, verdict unchanged (PASS 86). max_tokens raised (enhance 400→1500, parse 200→800) — reasoning model spent the first budget on reasoning.
- **Screenshots**: `docs/screenshots/bonk-ui.png`, `caffeine-ui.png` (1280×1750, real memos, Chromium headless), `home-ui.png` (1280×900, live UI).
- **Clean-room**: fresh `git clone` → stdlib-only imports, no secrets, no `.env` (only `.env.example`), server serves home 200 + `/api/config` + live `/api/trending`. Git commit `6d19ae0` (jamesmad07 / nultok4@gmail.com). NOT pushed — push + submit are the user's steps from HP.
- **Known limits**: Solana public RPC from this VM is rate-limited (429/403); wallet mode degrades gracefully and worked when an endpoint answered. GeckoTerminal/RugCheck/CoinGecko public endpoints all work keyless.

## Verifikasi 11 Des 19:3x WIB — Analyst key CoinGecko terpasang
- Key Analyst (dari email Brian/CoinGecko 19:09 WIB, berlaku s.d. 31 Des 2026) diterima dari tuan; disimpan di `.env` lokal (chmod 600, gitignored — TIDAK pernah di-commit, nilainya tidak dicatat di berkas mana pun).
- Temuan saat pemasangan: `COINGECKO_API_KEY` di `.env.example` ternyata BELUM dibaca kode mana pun (tidak ada loader dotenv, tidak ada header key). Diperbaiki: loader dotenv stdlib di `sentry/__init__.py` + `sentry/coingecko.py` kini pakai host Pro (`pro-api.coingecko.com`) + header `x-cg-pro-api-key` bila key ada, tetap host publik bila tidak ada.
- Tes live: ping Pro `{"gecko_says": "(V3) To the Moon!"}` — key VALID. Investigasi BONK end-to-end pasca-pemasangan: verdict PASS, skor 86 (identik dgn pra-key), errors [] — tidak ada 429, tidak ada regresi.
- Endpoint `top_holders` REST mengembalikan None (4xx — tidak tersedia di plan ini via REST) — ditangani graceful fallback, bukan error. Nilai Pro yang nyata di demo: rate limit naik dari ~6/menit (publik) ke 500 RPM, jadi investigasi live tidak akan kena 429. Top holders / Coin Insights tetap lewat MCP server bila dipakai, bukan REST.
