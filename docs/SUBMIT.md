# Submission checklist — Long Tail: AI Agents (Superteam Earn)

**Deadline: 15 Dec 2026, 23:59 UTC (= 16 Dec 06:59 WIB). Target: submit 14 Dec.**

## 1. Claim the complimentary Analyst key (do this FIRST — deadline 12 Dec 23:59 UTC)
- Form: https://tally.so/r/4arjxO
- Fields: email, name, X handle (optional), Superteam Earn profile link,
  GitHub profile URL (optional), country of residence (required).
- The key is emailed to you (Analyst plan, 500k calls, free until 31 Dec).
- The agent works WITHOUT it — but with it you can demo the keyed Pro
  endpoints. If claimed, put it in `.env` as `COINGECKO_API_KEY` (never commit).

## 2. Push the repo to GitHub (public)
```bash
cd ~/workspace/superteam/longtail-ai-agents
git init
git config user.name "jamesmad07"
git config user.email "nultok4@gmail.com"
git add -A
git commit -m "Longtail Sentry: Solana token due-diligence agent (CoinGecko x Superteam Long Tail)"
# create the repo on github.com/jamesmad07 (name: longtail-sentry) — public, no README init
git remote add origin https://github.com/jamesmad07/longtail-sentry.git
git branch -M main
git push -u origin main
```
- Verify: repo is public, README renders, no `.env` and no keys in the history
  (`git log --all -p | grep -i "api_key"` should be empty).

## 3. Record the demo video (≤ 3 minutes)
- Follow `docs/VIDEO_SCRIPT.md` shot by shot (BONK PASS + risky-mint HIGH RISK
  contrast, repo tour, optional LLM take, wallet mode).
- Upload to YouTube (unlisted OK) or Loom — link must work for anyone with the link.

## 4. Screenshots (2–4 for the README)
- BONK memo in the UI, risky-mint memo in the UI, UI home, terminal CLI run.
- Save under `docs/screenshots/` and check the README image links.

## 5. Submit on Superteam Earn (from HP — the machine cannot sign in)
- Listing: https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data
- Submit: live app/demo link (use the GitHub repo link — the agent has no
  hosted UI), public GitHub repo link, demo video link.
- The README already contains: setup steps, `.env.example`, "How CoinGecko API
  is used", "How Solana is used", screenshots, attribution.
- Confirm the submission shows as submitted; screenshot the confirmation.

## 6. Build in public (optional, recommended by the track)
- Post on X tagging @coingecko_api and @superteam with the repo + a short clip.

## Do NOT
- Do not commit `.env` or any API key. Do not submit slides/mock-ups.
- Do not enter the same project in another track.
- Do not fabricate results — every number in the demo must come from the live run.
