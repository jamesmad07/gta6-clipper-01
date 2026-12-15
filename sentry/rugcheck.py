"""RugCheck public API (api.rugcheck.xyz) — no key required.

Solana token risk report: risk score, named risks, authorities, top holders,
LP lock status, holder count. Score semantics (verified from RugCheck docs):
`score` is the raw unbounded sum of detected risks, `score_normalised` maps it
to 0-100 — in BOTH, higher = riskier. Good: raw < 1,000 (norm < ~21).
Warning: 1,000-5,000 (~21-40). Danger: > 5,000 (> ~40).

Caveat (verified): a brand-new token can score ~1 simply because nothing risky
is observable YET (e.g. still on a bonding curve). A low RugCheck score on a
hours-old token means "nothing detected yet", NOT "safe" — our verdict never
relies on this score alone; pool age and liquidity are separate signals.
"""
from .http import Client

BASE = "https://api.rugcheck.xyz/v1"


def score_band(raw, normalised):
    if raw is None:
        return None
    if raw < 1000:
        return "Good"
    if raw < 5000:
        return "Warning"
    return "Danger"


class RugCheck:
    def __init__(self, client=None):
        self.http = client or Client(min_interval=0.3)

    def report(self, mint):
        """Full token report. Returns the raw JSON (or raises HttpError)."""
        return self.http.get_json(f"{BASE}/tokens/{mint}/report", ttl=300)

    def summary(self, mint):
        """Lighter summary endpoint."""
        return self.http.get_json(f"{BASE}/tokens/{mint}/report/summary", ttl=300)

    @staticmethod
    def top_lp_locked_pct(report):
        """Best LP-locked percentage across known markets (None if unknown)."""
        best = None
        for m in report.get("markets") or []:
            lp = (m or {}).get("lp") or {}
            pct = lp.get("lpLockedPct")
            if pct is not None:
                best = pct if best is None else max(best, pct)
        return best

    @staticmethod
    def top_holder_share(report, n=10):
        """Combined % held by the top n holders (None if unknown)."""
        holders = report.get("topHolders") or []
        if not holders:
            return None
        return sum((h.get("pct") or 0) for h in holders[:n])
