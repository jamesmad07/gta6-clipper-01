"""Shared small helpers (formatting, time, numbers)."""
from datetime import datetime, timezone


def now_utc():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def fmt_usd(x):
    if x is None:
        return "—"
    try:
        x = float(x)
    except (TypeError, ValueError):
        return "—"
    if abs(x) >= 1_000_000_000:
        return f"${x / 1e9:.2f}B"
    if abs(x) >= 1_000_000:
        return f"${x / 1e6:.2f}M"
    if abs(x) >= 1_000:
        return f"${x / 1e3:.1f}K"
    if abs(x) >= 1:
        return f"${x:,.2f}"
    if abs(x) >= 0.01:
        return f"${x:.4f}"
    return f"${x:.8f}"


def pct_change(new, old):
    if not new or not old:
        return None
    try:
        return (new / old - 1.0) * 100.0
    except (TypeError, ZeroDivisionError):
        return None


def to_float(x):
    try:
        return float(x) if x is not None else None
    except (TypeError, ValueError):
        return None
