# SUBMIT — Rotation Radar (Superteam Earn, Long Tail: Analytics)

Deadline: **15 Dec 2026** (build window 1–15 Dec). Winners announced 22 Dec.
Do everything below from the HP (the machine cannot sign in to Superteam —
Cloudflare blocks the Google button there; the account is signed in on the HP).

## 0. What you need
- This folder: `~/workspace/superteam/longtail-analytics/` (index.html,
  styles.css, app.js, data/snapshot.json, README.md, research.md,
  DEMO_SCRIPT.md, .env.example)
- A GitHub account (jamesmad07) and the Superteam account (signed in on HP)

## 1. Create the public repo (5 min, from HP browser)
1. Go to https://github.com/new
2. Repository name: `rotation-radar` (or `rotation-radar-superteam`)
3. Public. No README/gitignore/license (files already exist locally).
4. Create repository.

> Note: the assistant tried to create this repo from the machine, but the
> GitHub App connection does not have repository-creation permission
> (403 from GitHub) — so this step has to be done by you on HP.

## 2. Upload the files (5 min, from HP browser)
1. On the new repo page: **Add file → Upload files**.
2. Upload everything in `longtail-analytics/` — keep the folder structure
   (`data/snapshot.json` must stay in `data/`, screenshots in
   `screenshots/`). Drag-and-drop the whole folder content at once.
3. Commit directly to `main`.

## 3. Turn on GitHub Pages — the live link (2 min)
1. Repo → **Settings → Pages** (left sidebar).
2. Source: **Deploy from a branch** → Branch `main`, folder `/ (root)`.
3. Save. Wait ~1 min. The live URL will be
   `https://jamesmad07.github.io/rotation-radar/`
4. Open it on the HP and check: the scoreboard, radar, Solana pulse and
   weekly note all render, badge shows LIVE DATA (or LIVE + SNAPSHOT).

## 4. Record the demo video (≤ 3 min)
- Follow `DEMO_SCRIPT.md` (screen-record the live site + voiceover).
- Upload to **YouTube as Unlisted** (or Loom / X). Anyone with the link
  must be able to view it. Copy the link.

## 5. Submit on Superteam (from HP, signed in)
1. Open https://superteam.fun/earn/listing/long-tail-analytics-data-and-media-with-coingecko-data
2. Click **Submit** (before 15 Dec).
3. Fill in:
   - **Live app / demo link:** the GitHub Pages URL from step 3
   - **Public GitHub repo:** the repo URL from step 1
   - **Demo video:** the YouTube/Loom link from step 4
   - Any description field: "Rotation Radar — narrative rotation tracker:
     which Solana narratives gain/lose market share, measured live from
     CoinGecko data (flows, breadth, onchain Solana pulse, auto-written
     weekly note)."
4. Submit. Screenshot the confirmation for the record.

## 6. What you do NOT need to do
- **Do NOT fill the CoinGecko Analyst-key form.** The app is designed to
  use only the no-key public API (a client-side key would be public and
  disqualifying). The form deadline (12 Dec 23:59 UTC) does not apply to
  this entry.
- **Do NOT pay anything.** No fees, no deposits, no paid API.

## 7. After submitting
- Tell the assistant: repo URL + live URL + video URL. The assistant will
  verify all three open correctly and record the submission.
- Optional (helps visibility, per the listing): post progress on X and tag
  @coingecko_api and @superteam.
