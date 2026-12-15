"""Investigation pipeline: resolve -> gather live data -> signals -> verdict -> memo.

Every figure in the memo is traceable to the live response it came from
(endpoint + fetch time). Nothing is invented: a missing datapoint is reported
as missing, and the verdict only uses what was actually observed.

Verdict bands (score starts at 100, deductions per signal):
  >= 80  PASS      — no material red flag found (still not "safe")
  55-79  CAUTION   — real concerns; read the flags before deciding
  < 55   HIGH RISK — one or more serious red flags
"""
import time
from datetime import datetime, timezone

from . import rugcheck as rc_mod
from . import solana as sol
from .coingecko import CoinGecko
from .geckoterminal import GeckoTerminal
from .http import base58ish
from .rugcheck import RugCheck
from .memo import render_memo
from .util import fmt_usd as _fmt_usd, now_utc as _now, pct_change as _pct, to_float as _to_float


class Signal:
    def __init__(self, name, level, value, detail, source):
        self.name = name            # short label
        self.level = level          # good | warn | danger | info
        self.value = value          # short value string
        self.detail = detail        # one-sentence evidence
        self.source = source        # where the figure came from

    def to_dict(self):
        return {"name": self.name, "level": self.level, "value": self.value,
                "detail": self.detail, "source": self.source}


class Investigation:
    def __init__(self, query):
        self.query = query
        self.kind = None            # "coin" | "mint"
        self.coin_id = None
        self.symbol = None
        self.name = None
        self.mint = None
        self.evidence = {}          # key -> (value, source)
        self.signals = []
        self.score = None
        self.verdict = None
        self.summary = ""
        self.watch = []
        self.sources = []           # [(label, fetched_at)]
        self.errors = []
        self.started_at = _now()
        self.duration_s = 0.0
        self.memo_md = ""
        self.memo_html = ""

    # -- evidence helpers -------------------------------------------------
    def ev(self, key, value, source):
        self.evidence[key] = (value, source)
        return value

    def ev_get(self, key, default=None):
        return self.evidence.get(key, (default, ""))[0]

    def add_source(self, label):
        if label not in [l for l, _ in self.sources]:
            self.sources.append((label, _now()))

    def signal(self, name, level, value, detail, source):
        self.signals.append(Signal(name, level, value, detail, source))


def _series_change(prices, hours):
    """% change of the last price vs the price ~`hours` ago (market_chart series)."""
    if not prices or len(prices) < 2:
        return None
    last_ts, last = prices[-1]
    target = last_ts - hours * 3600 * 1000
    ref = prices[0][1]
    for ts, p in prices:
        if ts >= target:
            ref = p
            break
    return _pct(last, ref)


def investigate(query, progress=None, llm=None):
    """Run the full pipeline. progress(step_label) is called as steps finish."""
    t0 = time.time()
    inv = Investigation(query)
    cg = CoinGecko()
    gt = GeckoTerminal()
    rug = RugCheck()

    def step(label):
        if progress:
            progress(label)

    # ---- 1. resolve ------------------------------------------------------
    step("Resolving token")
    q = (query or "").strip()
    if base58ish(q) and len(q) >= 32:
        inv.kind = "mint"
        inv.mint = q
        try:
            tok = gt.token("solana", q)
            attrs = (tok.get("data") or {}).get("attributes") or {}
            inv.symbol = (attrs.get("symbol") or "?").upper()
            inv.name = attrs.get("name") or inv.symbol
            inv.ev("gt_price", _to_float(attrs.get("price_usd")), "GeckoTerminal")
        except Exception as e:
            inv.errors.append(f"GeckoTerminal token lookup failed: {e}")
    else:
        inv.kind = "coin"
        try:
            results = cg.search(q)
        except Exception as e:
            inv.errors.append(f"CoinGecko search failed: {e}")
            results = []
        if not results:
            inv.errors.append(f"No CoinGecko match for '{q}'")
            inv.duration_s = time.time() - t0
            return inv
        # prefer exact symbol match, else best market-cap rank
        ql = q.lower()
        exact = [r for r in results if r.get("symbol", "").lower() == ql]
        pick = exact[0] if exact else sorted(
            results, key=lambda r: (r.get("market_cap_rank") or 10 ** 9))[0]
        inv.coin_id = pick["id"]
        inv.symbol = (pick.get("symbol") or "?").upper()
        inv.name = pick.get("name") or inv.symbol
        inv.ev("search_rank", pick.get("market_cap_rank"), "CoinGecko search")
    inv.add_source("CoinGecko search" if inv.kind == "coin" else "GeckoTerminal token")

    # ---- 2. market data (CoinGecko) --------------------------------------
    coin = {}
    if inv.coin_id:
        step("Fetching market data (CoinGecko)")
        try:
            coin = cg.coin(inv.coin_id)
            inv.add_source("CoinGecko /coins")
        except Exception as e:
            inv.errors.append(f"CoinGecko coin detail failed: {e}")
        md = coin.get("market_data") or {}
        cp = md.get("current_price") or {}
        inv.ev("price_usd", cp.get("usd"), "CoinGecko")
        inv.ev("mcap_usd", md.get("market_cap", {}).get("usd"), "CoinGecko")
        inv.ev("fdv_usd", md.get("fully_diluted_valuation", {}).get("usd"), "CoinGecko")
        inv.ev("vol24_usd", md.get("total_volume", {}).get("usd"), "CoinGecko")
        inv.ev("chg24", (md.get("price_change_percentage_24h_in_currency") or {}).get("usd")
               or md.get("price_change_percentage_24h"), "CoinGecko")
        inv.ev("chg7d", (md.get("price_change_percentage_7d_in_currency") or {}).get("usd"),
               "CoinGecko")
        inv.ev("chg30d", (md.get("price_change_percentage_30d_in_currency") or {}).get("usd"),
               "CoinGecko")
        inv.ev("ath_usd", (md.get("ath") or {}).get("usd"), "CoinGecko")
        inv.ev("ath_chg", (md.get("ath_change_percentage") or {}).get("usd"), "CoinGecko")
        inv.ev("circ_supply", md.get("circulating_supply"), "CoinGecko")
        inv.ev("total_supply", md.get("total_supply"), "CoinGecko")
        inv.ev("categories", coin.get("categories") or [], "CoinGecko")
        inv.ev("twitter_followers",
               ((coin.get("community_data") or {}).get("twitter_followers")), "CoinGecko")
        platforms = coin.get("platforms") or {}
        if platforms.get("solana"):
            inv.mint = platforms["solana"]
        links = coin.get("links") or {}
        inv.ev("homepage", (links.get("homepage") or [None])[0], "CoinGecko")
        inv.ev("twitter", links.get("twitter_screen_name"), "CoinGecko")

        step("Fetching 30-day price history (CoinGecko)")
        try:
            chart = cg.market_chart(inv.coin_id, days=30)
            prices = chart.get("prices") or []
            inv.ev("chg24_chart", _series_change(prices, 24), "CoinGecko market_chart")
            inv.ev("chg7d_chart", _series_change(prices, 24 * 7), "CoinGecko market_chart")
            inv.ev("chg30d_chart", _series_change(prices, 24 * 30), "CoinGecko market_chart")
            if prices:
                hi = max(p for _, p in prices)
                inv.ev("high30_usd", hi, "CoinGecko market_chart")
                inv.ev("drawdown30", _pct(prices[-1][1], hi), "CoinGecko market_chart")
            inv.add_source("CoinGecko market_chart (30d)")
        except Exception as e:
            inv.errors.append(f"market_chart failed: {e}")

    # ---- 3. onchain pools (GeckoTerminal) --------------------------------
    pools = []
    if inv.mint:
        step("Fetching onchain pools (GeckoTerminal)")
        try:
            tok = gt.token("solana", inv.mint)
            attrs = (tok.get("data") or {}).get("attributes") or {}
            if inv.ev_get("price_usd") is None:
                inv.ev("price_usd", _to_float(attrs.get("price_usd")), "GeckoTerminal")
            if inv.ev_get("fdv_usd") is None:
                inv.ev("fdv_usd", _to_float(attrs.get("fdv_usd")), "GeckoTerminal")
            if inv.ev_get("mcap_usd") is None:
                inv.ev("mcap_usd", _to_float(attrs.get("market_cap_usd")), "GeckoTerminal")
            if inv.ev_get("vol24_usd") is None:
                inv.ev("vol24_usd",
                       _to_float((attrs.get("volume_usd") or {}).get("h24")), "GeckoTerminal")
            inv.ev("total_supply_gt", _to_float(attrs.get("total_supply")), "GeckoTerminal")
            inv.add_source("GeckoTerminal token")
        except Exception as e:
            inv.errors.append(f"GeckoTerminal token failed: {e}")
        try:
            presp = gt.token_pools("solana", inv.mint)
            pools = presp.get("data") or []
            inv.add_source("GeckoTerminal pools")
        except Exception as e:
            inv.errors.append(f"GeckoTerminal pools failed: {e}")
        if pools:
            # primary pool = most liquid (the real market); oldest pool = token age
            def _reserve(p):
                return _to_float((p.get("attributes") or {}).get("reserve_in_usd")) or 0.0

            def _created(p):
                return (p.get("attributes") or {}).get("pool_created_at") or "9999"
            pools_sorted = sorted(pools, key=_reserve, reverse=True)
            top = (pools_sorted[0].get("attributes") or {})
            inv.ev("pool_address", pools_sorted[0].get("id", "").replace("solana_", ""),
                   "GeckoTerminal")
            inv.ev("pool_name", top.get("name"), "GeckoTerminal")
            inv.ev("pool_created", top.get("pool_created_at"), "GeckoTerminal")
            inv.ev("pool_liq_usd", _to_float(top.get("reserve_in_usd")), "GeckoTerminal")
            oldest = min((_created(p) for p in pools), default=None)
            inv.ev("token_first_seen", oldest if oldest != "9999" else None, "GeckoTerminal")
            reserves = []
            for p in pools[:5]:
                r = _to_float((p.get("attributes") or {}).get("reserve_in_usd"))
                if r:
                    reserves.append(r)
            if reserves:
                # top-5 pools combined; RugCheck's aggregate total replaces this later if present
                inv.ev("liq_usd", round(sum(reserves), 2), "GeckoTerminal")
            chg = top.get("price_change_percentage") or {}
            inv.ev("pool_chg_h24", _to_float(chg.get("h24")), "GeckoTerminal")
            inv.ev("pool_chg_h1", _to_float(chg.get("h1")), "GeckoTerminal")
            tx = (top.get("transactions") or {}).get("h24") or {}
            inv.ev("buys_h24", tx.get("buys"), "GeckoTerminal")
            inv.ev("sells_h24", tx.get("sells"), "GeckoTerminal")
            inv.ev("traders_h24", tx.get("unique_traders"), "GeckoTerminal")
            # recent trades for the top pool (sell-pressure read)
            try:
                tr = gt.pool_trades("solana", inv.ev_get("pool_address"))
                trades = tr.get("data") or []
                inv.ev("recent_trades", len(trades), "GeckoTerminal")
                if trades:
                    kinds = [((t.get("attributes") or {}).get("kind")) for t in trades]
                    inv.ev("recent_sell_share",
                           100.0 * kinds.count("sell") / max(len(kinds), 1), "GeckoTerminal")
            except Exception:
                pass

    # ---- 4. security (RugCheck) ------------------------------------------
    rug_report = None
    if inv.mint:
        step("Checking onchain security (RugCheck)")
        try:
            rug_report = rug.report(inv.mint)
            inv.add_source("RugCheck report")
            inv.ev("rug_score", rug_report.get("score"), "RugCheck")
            inv.ev("rug_score_norm", rug_report.get("score_normalised"), "RugCheck")
            inv.ev("rug_band", rc_mod.score_band(rug_report.get("score"),
                                                 rug_report.get("score_normalised")), "RugCheck")
            inv.ev("rug_risks", [(r.get("name"), r.get("level"))
                                 for r in rug_report.get("risks") or []], "RugCheck")
            inv.ev("mint_auth", (rug_report.get("token") or {}).get("mintAuthority")
                   or rug_report.get("mintAuthority"), "RugCheck")
            inv.ev("freeze_auth", (rug_report.get("token") or {}).get("freezeAuthority")
                   or rug_report.get("freezeAuthority"), "RugCheck")
            inv.ev("total_holders", rug_report.get("totalHolders"), "RugCheck")
            inv.ev("top10_share", RugCheck.top_holder_share(rug_report, 10), "RugCheck")
            inv.ev("top1_share", ((rug_report.get("topHolders") or [{}])[0].get("pct")),
                   "RugCheck")
            inv.ev("lp_locked_pct", RugCheck.top_lp_locked_pct(rug_report), "RugCheck")
            inv.ev("total_liq_usd", _to_float(rug_report.get("totalMarketLiquidity")),
                   "RugCheck")
            if inv.ev_get("total_liq_usd"):
                # aggregate liquidity across all pools — the most complete figure
                inv.ev("liq_usd", inv.ev_get("total_liq_usd"), "RugCheck")
            inv.ev("rugged", rug_report.get("rugged"), "RugCheck")
            creator = rug_report.get("creator")
            creator_addr = (creator.get("address") if isinstance(creator, dict)
                            else creator if isinstance(creator, str) else None)
            inv.ev("creator", creator_addr, "RugCheck")
            inv.ev("launchpad", rug_report.get("launchpad"), "RugCheck")
        except Exception as e:
            inv.errors.append(f"RugCheck failed: {e}")

    # ---- 5. holders / authorities via Solana RPC (best-effort) ------------
    if inv.mint:
        step("Reading holder data (Solana RPC, best-effort)")
        try:
            accts = sol.largest_accounts(inv.mint)
            if accts:
                total = None
                sup = sol.token_supply(inv.mint)
                if sup:
                    total = sup[0] / (10 ** sup[1])
                top10 = 0.0
                for a in accts[:10]:
                    amt = float(a.get("uiAmount") or 0)
                    if total:
                        top10 += 100.0 * amt / total
                if inv.ev_get("top10_share") is None and top10:
                    inv.ev("top10_share", round(top10, 2), "Solana RPC")
                inv.add_source("Solana RPC getTokenLargestAccounts")
        except Exception:
            pass
        try:
            mi = sol.mint_info(inv.mint)
            if mi:
                if inv.ev_get("mint_auth") is None:
                    inv.ev("mint_auth", mi.get("mint_authority"), "Solana RPC")
                if inv.ev_get("freeze_auth") is None:
                    inv.ev("freeze_auth", mi.get("freeze_authority"), "Solana RPC")
                inv.add_source("Solana RPC getAccountInfo (mint)")
        except Exception:
            pass

    # ---- 6. context: trending + comparables --------------------------------
    step("Checking context (trending + comparables)")
    if inv.coin_id:
        try:
            tr = cg.trending()
            ids = [(c.get("item") or {}).get("id") for c in tr.get("coins", [])]
            inv.ev("trending", inv.coin_id in ids, "CoinGecko trending")
        except Exception:
            pass
        cats = inv.ev_get("categories") or []
        # prefer a meme category (like-for-like peers), else Solana Ecosystem, else first
        cat = None
        for c in cats:
            if c and "meme" in c.lower():
                cat = c
                break
        if not cat:
            cat = next((c for c in cats if c == "Solana Ecosystem"), cats[0] if cats else None)
        if cat:
            try:
                cat_list = cg.categories()
                name_to_id = {c.get("name"): c.get("category_id") for c in cat_list}
                cat_id = name_to_id.get(cat, cat)
                peers = cg.markets(category=cat_id, per_page=5)
                inv.ev("peers", [{
                    "name": p.get("name"), "symbol": (p.get("symbol") or "").upper(),
                    "price": p.get("current_price"),
                    "mcap": p.get("market_cap"),
                    "chg24": p.get("price_change_percentage_24h"),
                } for p in peers], "CoinGecko markets")
                inv.add_source(f"CoinGecko markets (category: {cat})")
            except Exception:
                pass

    # ---- 7. signals + verdict ----------------------------------------------
    step("Scoring verdict")
    _score(inv, rug_report, pools)
    inv.duration_s = time.time() - t0

    # ---- 8. memo -------------------------------------------------------------
    rendered = render_memo(inv)
    inv.memo_md = rendered["markdown"]
    inv.memo_html = rendered["html"]
    if llm:
        try:
            inv.memo_md, inv.memo_html = llm.enhance_memo(inv, rendered)
        except Exception as e:
            inv.errors.append(f"LLM memo polish failed (kept deterministic memo): {e}")
    return inv


def _pool_age_hours(inv):
    created = inv.ev_get("pool_created")
    if not created:
        return None
    try:
        dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
        return (datetime.now(timezone.utc) - dt).total_seconds() / 3600.0
    except ValueError:
        return None


def _score(inv, rug_report, pools):
    score = 100
    ev = inv.ev_get

    def deduct(points, name, level, value, detail, source, watch_note=None):
        nonlocal score
        score -= points
        inv.signal(name, level, value, detail, source)
        if watch_note:
            inv.watch.append(watch_note)

    # --- authorities (highest-weight: a live mint/freeze authority is a loaded gun)
    mint_auth = ev("mint_auth")
    if mint_auth is None and inv.mint:
        inv.signal("Mint authority", "info", "renounced / none",
                   "No live mint authority reported — no one can mint new supply.",
                   "RugCheck / Solana RPC")
    elif mint_auth:
        deduct(25, "Mint authority", "danger", "LIVE",
               "Mint authority is still live — the supply can be inflated at will.",
               "RugCheck / Solana RPC",
               "Watch for mint-authority renouncement.")
    freeze_auth = ev("freeze_auth")
    if freeze_auth is None and inv.mint:
        inv.signal("Freeze authority", "info", "renounced / none",
                   "No live freeze authority — holdings cannot be frozen.",
                   "RugCheck / Solana RPC")
    elif freeze_auth:
        deduct(15, "Freeze authority", "danger", "LIVE",
               "Freeze authority is still live — holder funds can be frozen.",
               "RugCheck / Solana RPC",
               "Watch for freeze-authority renouncement.")

    # --- RugCheck band + named risks
    band = ev("rug_band")
    if band == "Warning":
        deduct(10, "RugCheck score", "warn", f"{ev('rug_score')} (norm {ev('rug_score_norm')})",
               "RugCheck rates this token Warning — moderate onchain risk.",
               "RugCheck")
    elif band == "Danger":
        deduct(25, "RugCheck score", "danger", f"{ev('rug_score')} (norm {ev('rug_score_norm')})",
               "RugCheck rates this token Danger — multiple serious onchain red flags.",
               "RugCheck")
    elif band == "Good":
        inv.signal("RugCheck score", "good", f"{ev('rug_score')} (norm {ev('rug_score_norm')})",
                   "RugCheck rates this token Good — low onchain risk by its checks.",
                   "RugCheck")
    for name, level in (ev("rug_risks") or []):
        if name in ("Mutable metadata",):
            continue  # low-signal, already covered by the band
        lv = "danger" if level == "danger" else "warn"
        deduct(8 if lv == "danger" else 3, f"Risk: {name}", lv, level or "",
               f"RugCheck flags '{name}' ({level}).", "RugCheck")
    if ev("rugged"):
        deduct(40, "Rugged", "danger", "YES",
               "RugCheck marks this token as rugged.", "RugCheck")

    # --- holder concentration
    top10 = ev("top10_share")
    if top10 is not None:
        if top10 > 50:
            deduct(15, "Top-10 holders", "danger", f"{top10:.1f}%",
                   "Top 10 holders control over half the supply — one coordinated exit hurts.",
                   "RugCheck / Solana RPC")
        elif top10 > 35:
            deduct(8, "Top-10 holders", "warn", f"{top10:.1f}%",
                   "Top 10 holders control over a third of the supply.",
                   "RugCheck / Solana RPC")
        elif top10 > 25:
            deduct(4, "Top-10 holders", "warn", f"{top10:.1f}%",
                   "Top 10 holders control over a quarter of the supply.",
                   "RugCheck / Solana RPC")
        else:
            inv.signal("Top-10 holders", "good", f"{top10:.1f}%",
                       "Holder base looks spread out — no single cluster dominates.",
                       "RugCheck / Solana RPC")
    else:
        inv.signal("Top-10 holders", "info", "unknown",
                   "Holder concentration could not be read from any source.",
                   "—")

    # --- LP lock
    lp = ev("lp_locked_pct")
    if lp is not None:
        if lp < 50:
            deduct(15, "LP locked", "danger", f"{lp:.0f}%",
                   "Less than half of liquidity is locked — the pool can be pulled.",
                   "RugCheck")
        elif lp < 90:
            deduct(5, "LP locked", "warn", f"{lp:.0f}%",
                   "Most liquidity is locked, but a slice is still free.",
                   "RugCheck")
        else:
            inv.signal("LP locked", "good", f"{lp:.0f}%",
                       "Liquidity is (almost) fully locked — a classic pull is hard.",
                       "RugCheck")
    else:
        inv.signal("LP locked", "info", "unknown",
                   "LP lock status could not be read.", "—")

    # --- liquidity vs FDV (aggregate liquidity, not just the top pool)
    liq = ev("liq_usd") or ev("pool_liq_usd")
    fdv = ev("fdv_usd") or ev("mcap_usd")
    if liq and fdv:
        inv.ev("liq_fdv_pct", round(100.0 * liq / fdv, 2), "derived")
    ratio = ev("liq_fdv_pct")
    if liq is not None and liq < 10_000:
        # absolute size matters more than the ratio for micro-caps: a $1k pool
        # is untradable no matter how big its share of a $2k FDV is
        if liq < 1_000:
            deduct(12, "Absolute liquidity", "danger", f"${liq:,.0f}",
                   "Total liquidity under $1,000 — a single small sell moves the price hard.",
                   "GeckoTerminal / RugCheck")
        else:
            deduct(8, "Absolute liquidity", "warn", f"${liq:,.0f}",
                   "Total liquidity under $10,000 — a thin market.",
                   "GeckoTerminal / RugCheck")
    elif liq and fdv:
        if ratio < 1:
            deduct(12, "Liquidity / FDV", "danger", f"{ratio:.2f}%",
                   "Liquidity is under 1% of fully-diluted value — exits move the price a lot.",
                   "GeckoTerminal / RugCheck")
        elif ratio < 3:
            deduct(6, "Liquidity / FDV", "warn", f"{ratio:.2f}%",
                   "Liquidity is thin relative to value — expect slippage on size.",
                   "GeckoTerminal / RugCheck")
        else:
            inv.signal("Liquidity / FDV", "good", f"{ratio:.2f}%",
                       "Liquidity is a healthy share of value.", "GeckoTerminal / RugCheck")
    elif liq is None:
        inv.signal("Liquidity", "info", "unknown",
                   "Pool liquidity could not be read.", "—")

    # --- dormant token: old but nobody trades it
    vol24 = ev("vol24_usd")
    holders = ev("total_holders")
    first_seen = ev("token_first_seen")
    if first_seen and vol24 is not None and vol24 < 100:
        deduct(6, "Dormant", "warn", f"${vol24:.2f} 24h volume",
               "Near-zero 24h volume despite the token existing for a while — "
               "effectively no market.",
               "GeckoTerminal")
    if first_seen and holders is not None and holders < 20:
        deduct(6, "Holders", "warn", f"{holders} holders",
               "Fewer than 20 holders on a token that is not brand new.",
               "RugCheck")

    # --- pool age (new = unproven; also caps the meaning of a low RugCheck score)
    age_h = _pool_age_hours(inv)
    if age_h is not None:
        inv.ev("pool_age_h", round(age_h, 1), "derived")
        if age_h < 24:
            deduct(10, "Pool age", "warn", f"{age_h:.0f}h",
                   "Pool is under a day old — a low risk score here means 'nothing detected "
                   "yet', not 'safe'.",
                   "GeckoTerminal")
        elif age_h < 24 * 7:
            deduct(4, "Pool age", "warn", f"{age_h / 24:.1f}d",
                   "Pool is under a week old — short track record.", "GeckoTerminal")
        else:
            inv.signal("Pool age", "good", f"{age_h / 24:.1f}d",
                       "Pool has been trading for a while.", "GeckoTerminal")

    # --- buy/sell flow (needs enough trades to mean anything)
    buys, sells = ev("buys_h24"), ev("sells_h24")
    if buys is not None and sells is not None and (buys + sells) >= 10:
        sell_share = 100.0 * sells / (buys + sells)
        inv.ev("sell_share_h24", round(sell_share, 1), "derived")
        if sell_share > 65:
            deduct(6, "24h flow", "warn", f"{sell_share:.0f}% sells",
                   "Sellers dominate the last 24h of pool trades.", "GeckoTerminal")
        elif sell_share < 35:
            inv.signal("24h flow", "good", f"{100 - sell_share:.0f}% buys",
                       "Buyers dominate the last 24h of pool trades.", "GeckoTerminal")
        else:
            inv.signal("24h flow", "info", f"{sell_share:.0f}% sells",
                       "Buy/sell flow is roughly balanced over 24h.", "GeckoTerminal")

    # --- price action
    chg24 = ev("chg24")
    if chg24 is None:
        chg24 = ev("chg24_chart")
    if chg24 is not None:
        if chg24 < -20:
            deduct(3, "24h price", "warn", f"{chg24:.1f}%",
                   "Sharp 24h drop — momentum is against it right now.", "CoinGecko")
        elif chg24 > 20:
            inv.signal("24h price", "info", f"+{chg24:.1f}%",
                       "Sharp 24h rise — check it is not a spike before chasing.",
                       "CoinGecko")
        else:
            inv.signal("24h price", "info", f"{chg24:+.1f}%",
                       "No extreme 24h move.", "CoinGecko")
    dd = ev("drawdown30")
    if dd is not None and dd < -70:
        deduct(3, "30d drawdown", "warn", f"{dd:.0f}%",
               "Price is 70%+ below its 30-day high.", "CoinGecko")
    vol = ev("vol24_usd")
    mcap = ev("mcap_usd")
    if vol and mcap:
        vm = 100.0 * vol / mcap
        inv.ev("vol_mcap_pct", round(vm, 2), "derived")
        if vm < 1:
            deduct(4, "Volume / mcap", "warn", f"{vm:.2f}%",
                   "24h volume is under 1% of market cap — thin trading.", "CoinGecko")

    # --- context
    if ev("trending"):
        inv.signal("Trending", "info", "yes",
                   "Currently trending on CoinGecko — attention is high (attention is not quality).",
                   "CoinGecko trending")
    if ev("twitter_followers"):
        inv.signal("Community", "info", f"{int(ev('twitter_followers')):,} X followers",
                   "Official X account follower count, as reported by CoinGecko.",
                   "CoinGecko")

    if inv.coin_id is None and inv.mint:
        deduct(5, "CoinGecko listing", "warn", "not listed",
               "Token is not listed on CoinGecko — less verified information exists.",
               "CoinGecko search")

    inv.score = max(0, min(100, score))
    if inv.score >= 80:
        inv.verdict = "PASS"
        inv.summary = ("No material red flag in the data checked. Worth a closer look — "
                       "this is research, not a buy signal.")
    elif inv.score >= 55:
        inv.verdict = "CAUTION"
        inv.summary = ("Real concerns in the data. Understand the flags below before "
                       "putting money in.")
    else:
        inv.verdict = "HIGH RISK"
        inv.summary = ("One or more serious red flags. The data says: stay away unless "
                       "you can disprove a flag yourself.")
