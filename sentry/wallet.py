"""Wallet mode: value a Solana wallet's holdings with live prices.

Reads token accounts from Solana RPC (best-effort, see sentry/solana.py),
prices each holding via GeckoTerminal (keyless), and reports total value,
concentration and the biggest positions. A holding whose token is a known
risk can be investigated in full with the token pipeline.
"""
import time
from datetime import datetime, timezone

from . import solana as sol
from .geckoterminal import GeckoTerminal


def investigate_wallet(address, progress=None):
    t0 = time.time()
    gt = GeckoTerminal()
    out = {"address": address, "holdings": [], "total_usd": 0.0,
           "errors": [], "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
           "duration_s": 0.0}

    def step(label):
        if progress:
            progress(label)

    step("Reading token accounts (Solana RPC)")
    accts = sol.wallet_token_accounts(address)
    if accts is None:
        out["errors"].append(
            "Solana RPC is unreachable from here (public endpoints rate-limited). "
            "Set SOLANA_RPC_URL to a personal RPC endpoint and retry.")
        out["duration_s"] = time.time() - t0
        return out
    if not accts:
        out["errors"].append("No token holdings with a non-zero balance found.")
        out["duration_s"] = time.time() - t0
        return out

    step(f"Pricing {len(accts)} holdings (GeckoTerminal)")
    for a in sorted(accts, key=lambda x: -x["uiAmount"])[:20]:
        price, symbol, name = None, None, None
        try:
            tok = gt.token("solana", a["mint"])
            attrs = (tok.get("data") or {}).get("attributes") or {}
            price = float(attrs.get("price_usd")) if attrs.get("price_usd") else None
            symbol = attrs.get("symbol")
            name = attrs.get("name")
        except Exception:
            pass
        value = (a["uiAmount"] * price) if price else None
        out["holdings"].append({
            "mint": a["mint"], "symbol": (symbol or "?").upper(),
            "name": name or a["mint"][:8], "amount": a["uiAmount"],
            "price_usd": price, "value_usd": value,
        })
    out["holdings"].sort(key=lambda h: -(h["value_usd"] or 0))
    out["total_usd"] = sum(h["value_usd"] or 0 for h in out["holdings"])
    if out["total_usd"] > 0:
        for h in out["holdings"]:
            h["share_pct"] = round(100.0 * (h["value_usd"] or 0) / out["total_usd"], 1)
    out["duration_s"] = time.time() - t0
    return out


def wallet_memo(w):
    lines = [f"# Wallet report: `{w['address']}`", "",
             f"Total value (priced holdings): "
             f"${w['total_usd']:,.2f}" if w["total_usd"] else "Total value: unknown — no holding could be priced.",
             f"_Fetched {w['fetched_at']}; took {w['duration_s']:.1f}s._", ""]
    if w["holdings"]:
        lines += ["## Holdings", "",
                  "| Token | Amount | Price | Value | Share |",
                  "|---|---|---|---|---|"]
        for h in w["holdings"]:
            price = f"${h['price_usd']:.6f}" if h.get("price_usd") else "—"
            value = f"${h['value_usd']:,.2f}" if h.get("value_usd") else "—"
            share = f"{h['share_pct']}%" if h.get("share_pct") is not None else "—"
            lines.append(f"| {h['name']} ({h['symbol']}) | {h['amount']:,.2f} | "
                         f"{price} | {value} | {share} |")
        lines.append("")
        top = w["holdings"][0]
        if top.get("share_pct") and top["share_pct"] > 50:
            lines.append(f"**Concentration flag:** {top['name']} is {top['share_pct']}% "
                         "of the priced value — a single-token wallet.")
            lines.append("")
    if w["errors"]:
        lines += ["## Gaps", ""]
        lines += [f"- {e}" for e in w["errors"]]
    lines += ["", "---",
              "_Prices by [GeckoTerminal](https://www.geckoterminal.com/) (CoinGecko onchain); "
              "holdings by [Solana RPC](https://docs.solana.com/api/http)._"]
    return "\n".join(lines)
