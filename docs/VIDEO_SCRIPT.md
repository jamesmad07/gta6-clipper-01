# Demo video script — Longtail Sentry (max 3:00)

Record a screen capture with voiceover. No slides, no mock-ups: everything on
screen is the real agent running on live data. Total target: 2:50.

## 0:00–0:15 — Hook (the problem)
- Screen: a fresh pump.fun token page (or the GeckoTerminal new-pools list).
- Say: "Every day, thousands of new Solana tokens launch. Before you buy one,
  you ask one question — is this safe? The usual answer is vibes. This agent
  answers with evidence."
- Cut to the Longtail Sentry UI (http://127.0.0.1:8000).

## 0:15–0:50 — Demo 1: a legit token (BONK)
- Type `BONK`, click Investigate.
- Narrate the live steps as they stream: "It resolves the token, pulls market
  data from CoinGecko, pools from GeckoTerminal, the security report from
  RugCheck, and holder data from Solana RPC."
- Memo appears. Point at the verdict banner: "PASS, 86 out of 100."
- Scroll the key-numbers table: "Price, market cap, volume, liquidity,
  holders — every number cites its source."
- Point at the one concern: "Top-10 holders at 40% — the agent flags it,
  but the authorities are renounced and liquidity is locked, so it passes."

## 0:50–1:35 — Demo 2: the contrast (risky mint)
- Paste the mint `NbZ2xKnwN2L83YEw73PKwXjxxnZKZyjgcL7GceJpump`, click Investigate.
- Verdict appears: "HIGH RISK, 32 out of 100."
- Read the red flags aloud: "Top 10 holders own 100% of supply. Total
  liquidity is $1,275. Seven holders. Four cents of volume in 24 hours —
  the token exists since March but nobody trades it."
- Say: "Same agent, same checks. The verdict flips because the evidence
  flips. Nothing here is a guess — every line has a source."

## 1:35–2:05 — How it works (repo tour, 30 seconds)
- Show the repo in the editor/terminal: `sentry/` modules, `cli.py`,
  `server.py`, `web/index.html`.
- Say: "Python standard library only — no installs, no API keys. A judge
  runs one command and it works. The numbers come from CoinGecko, CoinGecko
  onchain via GeckoTerminal, RugCheck, and Solana RPC — and the README says
  exactly how each is used."
- Quick flash of the README sections "How CoinGecko API is used" and
  "How Solana is used".

## 2:05–2:30 — LLM Analyst take (optional, if key configured)
- Run `python3 cli.py investigate BONK --llm` in the terminal (or tick the
  "Use AI" box in the UI).
- Show the "Analyst take" paragraph in the memo.
- Say: "The LLM writes prose only. It never produces numbers — every figure
  is checked against the evidence before it reaches the memo, and a paragraph
  with an invented number is dropped."

## 2:30–2:50 — Wallet mode + close
- Switch the UI to "Wallet holdings", paste a Solana wallet address.
- Show the holdings table with live values.
- Close on the UI: "Longtail Sentry — due diligence for Solana tokens,
  grounded in live data. Repo link in the submission. Not financial advice."

## Recording checklist
- [ ] Run both demo investigations ONCE before recording (warm the caches so
      the steps stream fast; live numbers will still be fresh).
- [ ] 1080p, browser zoom 100%, dark UI is already the default.
- [ ] Keep the cursor still when the memo renders; scroll slowly.
- [ ] Upload to YouTube (unlisted is fine) or Loom, link must be viewable
      by anyone with the link.
- [ ] Take 2–4 screenshots during the same session for the README
      (BONK memo, risky memo, UI home).
