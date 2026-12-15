# Research — Rotation Radar (Superteam Earn, Long Tail: Analytics)

## 1. The listing (read 11 Dec 2026, 17:48 WIB)

- **Track:** Long Tail: Analytics, Data & Media with CoinGecko Data
- **Link:** https://superteam.fun/earn/listing/long-tail-analytics-data-and-media-with-coingecko-data
- **Prizes:** 1st $3,000 USDC + 1y Lite plan ($5,988) · 2nd $2,000 + Lite ·
  3rd $1,250 + Lite · 4th/5th Analyst plan only (no cash)
- **Deadline:** build window 1–15 Dec 2026 (submit by ~15 Dec); winners
  announced 22 Dec 2026. 382 submissions at scout time.
- **Solo allowed**, global. AI tools officially supported (CoinGecko MCP,
  Claude Code, Cursor, Codex). Static site with no backend is explicitly fine.

## 2. What judges look for (verbatim from the listing)

- **Usefulness:** a real problem for a specific user. Would someone use it
  next week?
- **CoinGecko data at work:** the data drives the product, and it's used well.
- **Execution:** it works end to end, and a judge can run it from the README.
- **Solana integration:** meaningful use of Solana — onchain data, wallets,
  payments, programs, Actions or Blinks.
- **Design and demo:** clear UX and a clear 3-minute story.
- **This track's lens:** is the insight original and accurate, and would
  people share it?

## 3. What to submit

- Link to live app/demo · public GitHub repo · demo video ≤ 3 min
  (YouTube/Loom/X, viewable by anyone with the link)
- README with setup steps + `.env.example` (no real keys), a "How CoinGecko
  API is used" section, a "How Solana is used" section, 2–4 screenshots/GIFs
- CoinGecko API data attributed wherever shown (brand guide)
- NOT considered: slides/mock-ups/concept video without a working build;
  projects that mention CoinGecko without meaningful use; a Builder-Kit
  recipe with a new skin; leaked keys / fabricated results / one project in
  several tracks.

## 4. Eligibility constraints (binding)

- Built during the hackathon (from 1 Dec 2026). New project — complies.
- One project, one track. This entry is Analytics only.
- CoinGecko API data must be core. It is: every number on the page is
  CoinGecko data.
- Must use Solana: live Solana DEX pools (onchain API, network `solana`),
  Solana ecosystem board, SOL price path, Solana-native sectors.
- Never commit API keys. None used, none committed.

## 5. Idea selection — why narrative rotation

The listing suggests five ideas. Evaluated 11 Dec:

| Idea | Verdict |
|---|---|
| Launchpad survival study | Needs onchain megafilter + new-pools endpoints — both require a paid API key. Rejected. |
| **Narrative rotation tracker** | **Chosen.** Suggested by the listing itself (= aligns with judges), needs only free endpoints, produces an original shareable insight, and no other entry type in the track measures *flows* rather than prices. |
| Live chart embeds for writers | Useful but thin — an embed widget, not an insight. |
| Treasury company risk tracker | Interesting, but needs company market caps from another source + a risk model; weaker Solana link. |
| Daily market recap generator | A generator, not a tool people return to; video/thread output is one-off. |

**Winning angle:** 382 submissions, most will be generic price dashboards
and token lists. Rotation Radar is the only one (to our knowledge) that
answers "where is the money *moving*" — share-of-market flows, breadth
divergence, and an auto-written data story. That is exactly the track's lens:
original insight, accurate, shareable.

## 6. Free-API findings (verified live, 11 Dec 2026)

- Public API v3 works with **no key** and open CORS (`*`).
- **Rate limit is brutal: ~6 calls/minute per IP.** Verified twice: 6 calls
  succeed, the 7th+ returns 429 for the rest of the minute.
- `/onchain/networks/solana/trending_pools` works without a key **most of the
  time** but intermittently returns 401 (verified 11 Dec 11:00 UTC).
- `/onchain/networks/solana/new_pools` always 401 without a key.
- `/coins/markets` does **not** return per-coin categories, but accepts up to
  250 `ids` in one call — verified: 102 ids → 102 coins, none missing.
- `/coins/markets` returns 7d/30d **price** change but NOT 7d/30d market-cap
  change → past market caps are estimated from price change (disclosed).
- `solana-ecosystem` category aggregate returns MC 0 (data quirk), but
  `/coins/markets?category=solana-ecosystem` returns coins fine.

**Design consequences (the most important engineering decision):**
- The whole app makes **6 calls per refresh**, all parallel: global,
  trending, SOL price, SOL chart, onchain trending pools, and ONE
  `/coins/markets?ids=` call with all 104 sector coins.
- Each call is independent: if one fails, only that section falls back to
  the real build-time snapshot (badge shows LIVE / LIVE+SNAPSHOT / SNAPSHOT).
- 10-minute browser cache so refreshes don't re-hammer the API.
- Sector membership = top 10 coins per category (snapshot 11 Dec); all
  values live.

## 7. Data findings (snapshot 11 Dec 2026, 10:48 UTC — real numbers)

- Total market $1.71T, BTC dominance 54.9%, SOL $57.84 (−5.0% 24h, −31% 30d).
- **Prediction Markets is the only narrative gaining share over 7d**
  (+0.011 share-points). Everything else lost share — money sitting in
  majors, not rotating between stories.
- **DeFi is the biggest 30d drain** (−0.877 share-points in the top-10
  computation; −1.222 on top-25).
- **RWA has the best breadth** (5/10 coins up) but still loses share —
  a breadth divergence: rally carried by small names, heavyweights lag.
- DEX breadth is 0/10 — the thinnest sector this week.
- Tokenized Stocks (xStocks on Solana) leads the relative momentum rank.

## 8. Competitor pattern (what usually wins hackathon analytics tracks)

- Winners are **tools with a point of view**, not dashboards: a specific
  question, answered with data, in one screen.
- Shareable output matters (the track lens says so): the auto-written weekly
  note + the hero insight line are built for that.
- Judges run the README: zero-setup static site, no keys, works from a
  plain file server — lowest possible friction.
- Demo video under 3 minutes that tells the story in order: problem →
  the flow → the insight → the Solana pulse.

## 9. Risks & mitigations

| Risk | Mitigation |
|---|---|
| Free API 429s for judges | 6-call design + per-section snapshot fallback + honest badge + 10-min cache |
| Onchain pools 401 | Snapshot fallback for that section only; Solana integration does not depend on it alone (ecosystem board + SOL chart + Solana sectors remain) |
| "Just another dashboard" | Rotation framing, breadth divergence, auto-written note — the insight is the product |
| Video not recorded yet | DEMO_SCRIPT.md ready; user records on phone (screen recording + voiceover) |
| Submit needs sign-in | Machine cannot sign in (Cloudflare blocks the Google button) — submit from the user's HP, see SUBMIT.md |

## 10. Sources

- Listing: https://superteam.fun/earn/listing/long-tail-analytics-data-and-media-with-coingecko-data
- CoinGecko API docs: https://docs.coingecko.com/
- CoinGecko attribution guide: https://brand.coingecko.com/
- Endpoints verified live 11 Dec 2026 (see `data/capture.py` + `data/snapshot.json`,
  captured 2026-12-11T10:48:56Z).
