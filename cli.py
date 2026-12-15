"""Longtail Sentry — Solana token due-diligence agent (CLI)."""
import argparse
import json
import sys

from sentry.investigate import investigate
from sentry.llm import LLM
from sentry.wallet import investigate_wallet, wallet_memo


def main():
    ap = argparse.ArgumentParser(description="Longtail Sentry — Solana token due-diligence agent")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_inv = sub.add_parser("investigate", help="Investigate a token (ticker, name or mint address)")
    p_inv.add_argument("query")
    p_inv.add_argument("--llm", action="store_true", help="Use the LLM for the Analyst take (needs LLM_* env)")
    p_inv.add_argument("--json", action="store_true", help="Print the structured result as JSON")
    p_inv.add_argument("--out", help="Write the memo markdown to this file")

    p_w = sub.add_parser("wallet", help="Value a Solana wallet's holdings")
    p_w.add_argument("address")
    p_w.add_argument("--json", action="store_true")

    args = ap.parse_args()

    if args.cmd == "investigate":
        llm = LLM() if args.llm else None
        if args.llm and not llm.available():
            print("LLM requested but LLM_BASE_URL/LLM_API_KEY/LLM_MODEL are not all set.",
                  file=sys.stderr)
            print("Continuing in deterministic mode.", file=sys.stderr)
            llm = None
        inv = investigate(args.query, progress=lambda s: print(f"  … {s}", file=sys.stderr),
                          llm=llm)
        if args.json:
            print(json.dumps({
                "query": inv.query, "name": inv.name, "symbol": inv.symbol,
                "mint": inv.mint, "verdict": inv.verdict, "score": inv.score,
                "summary": inv.summary,
                "signals": [s.to_dict() for s in inv.signals],
                "evidence": {k: v for k, (v, _) in inv.evidence.items()},
                "errors": inv.errors, "duration_s": round(inv.duration_s, 1),
            }, indent=2))
        else:
            print(inv.memo_md)
        if args.out:
            with open(args.out, "w") as f:
                f.write(inv.memo_md)
            print(f"\nMemo written to {args.out}", file=sys.stderr)
        return 0 if inv.verdict else 1

    if args.cmd == "wallet":
        w = investigate_wallet(args.address, progress=lambda s: print(f"  … {s}", file=sys.stderr))
        if args.json:
            print(json.dumps(w, indent=2))
        else:
            print(wallet_memo(w))
        return 0


if __name__ == "__main__":
    sys.exit(main())
