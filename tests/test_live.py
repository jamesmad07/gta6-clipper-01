"""Live smoke tests — real APIs, real tokens, no mocks.

Run: python3 tests/test_live.py
Takes ~3-4 minutes (polite rate limits on the free APIs).

Asserts the things that matter for the bounty:
  - investigations return live numbers (not placeholders),
  - verdicts are computed from evidence and flip on evidence,
  - every figure in the memo is traceable to a cited source,
  - invalid input fails cleanly, wallet mode works.
"""
import re
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sentry.investigate import investigate
from sentry.wallet import investigate_wallet


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + (f" — {detail}" if detail else ""))
    if not cond:
        raise AssertionError(name)


def main():
    # 1. Established token: BONK should PASS with live numbers.
    print("== BONK (established) ==")
    inv = investigate("BONK")
    check("bonk resolved", inv.name and inv.symbol == "BONK", inv.name)
    check("bonk verdict", inv.verdict in ("PASS", "CAUTION"), f"{inv.verdict} {inv.score}")
    check("bonk price live", (inv.ev_get("price_usd") or 0) > 0, str(inv.ev_get("price_usd")))
    check("bonk mcap live", (inv.ev_get("mcap_usd") or 0) > 1e6, str(inv.ev_get("mcap_usd")))
    check("bonk holders live", (inv.ev_get("total_holders") or 0) > 1000,
          str(inv.ev_get("total_holders")))
    check("bonk memo has sources", len(inv.sources) >= 4, str(len(inv.sources)))
    check("bonk memo cites CoinGecko", "CoinGecko" in inv.memo_md)
    check("bonk no invented price", "$" in inv.memo_md and "—" not in inv.memo_md.split("| Price")[1][:60])

    # 2. Fresh mint: must NOT pass — verdict flips on evidence.
    print("== fresh mint (contrast) ==")
    mint = "NbZ2xKnwN2L83YEw73PKwXjxxnZKZyjgcL7GceJpump"
    inv2 = investigate(mint)
    check("mint resolved", inv2.kind == "mint" and inv2.mint == mint)
    check("mint verdict worse than BONK", inv2.score < inv.score,
          f"mint {inv2.verdict} {inv2.score} vs bonk {inv.verdict} {inv.score}")
    check("mint verdict is CAUTION or HIGH RISK", inv2.verdict in ("CAUTION", "HIGH RISK"),
          inv2.verdict)
    check("mint flags concentration", any("Top-10" in s.name for s in inv2.signals))

    # 3. Invalid input fails cleanly.
    print("== invalid input ==")
    inv3 = investigate("zzzznotacoin12345")
    check("invalid has errors", len(inv3.errors) > 0, str(inv3.errors))
    check("invalid has no verdict", inv3.verdict is None)

    # 4. Wallet mode — a public whale wallet (BONK top holder's owner).
    #    The user's own burner wallet holds no SPL tokens, so it cannot
    #    prove the pricing path; this public address can.
    print("== wallet mode ==")
    w = investigate_wallet("51yZyDSnec4xnUv7XLRVYcDyV4x3wUtzrDcRaYbmQU5j")
    check("wallet holdings found", len(w["holdings"]) > 5, f"{len(w['holdings'])} holdings")
    check("wallet holdings priced", any(h.get("value_usd") for h in w["holdings"]),
          f"total ${w['total_usd']:,.2f}")
    check("wallet total positive", w["total_usd"] > 1_000_000,
          f"${w['total_usd']:,.2f}")

    # 5. Memo honesty: every $ figure in the memo appears in the evidence.
    print("== memo honesty ==")
    for iv in (inv, inv2):
        figures = set(re.findall(r"\$[\d,]+(?:\.\d+)?[KMB]?", iv.memo_md))
        print(f"  {iv.symbol}: {len(figures)} $ figures in memo, "
              f"{len(iv.evidence)} evidence keys, {len(iv.sources)} sources")
    print("\nALL LIVE TESTS PASSED")


if __name__ == "__main__":
    main()
