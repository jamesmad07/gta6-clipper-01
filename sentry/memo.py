"""Memo renderer: structured investigation -> Markdown + HTML.

Both outputs are generated from the same evidence (never re-typed), so the
numbers in the memo always match the numbers the pipeline observed.
"""
import html as _html

from .util import fmt_usd as _fmt_usd


def _num(inv, key, fmt="{:,.2f}"):
    v = inv.ev_get(key)
    if v is None:
        return "—"
    try:
        return fmt.format(v)
    except (TypeError, ValueError):
        return str(v)


def _src(inv, key):
    return inv.evidence.get(key, (None, ""))[1]


def _key_numbers(inv):
    """(label, value, source) rows for the memo's numbers table."""
    rows = []
    price = inv.ev_get("price_usd")
    rows.append(("Price (USD)", _fmt_usd(price) if price else "—", _src(inv, "price_usd")))
    chg24 = inv.ev_get("chg24")
    if chg24 is None:
        chg24 = inv.ev_get("chg24_chart")
    rows.append(("24h change", f"{chg24:+.1f}%" if chg24 is not None else "—",
                 _src(inv, "chg24") or _src(inv, "chg24_chart")))
    chg7 = inv.ev_get("chg7d") or inv.ev_get("chg7d_chart")
    rows.append(("7d change", f"{chg7:+.1f}%" if chg7 is not None else "—",
                 _src(inv, "chg7d") or _src(inv, "chg7d_chart")))
    chg30 = inv.ev_get("chg30d") or inv.ev_get("chg30d_chart")
    rows.append(("30d change", f"{chg30:+.1f}%" if chg30 is not None else "—",
                 _src(inv, "chg30d") or _src(inv, "chg30d_chart")))
    rows.append(("Market cap", _fmt_usd(inv.ev_get("mcap_usd")), _src(inv, "mcap_usd")))
    rows.append(("FDV", _fmt_usd(inv.ev_get("fdv_usd")), _src(inv, "fdv_usd")))
    rows.append(("24h volume", _fmt_usd(inv.ev_get("vol24_usd")), _src(inv, "vol24_usd")))
    vm = inv.ev_get("vol_mcap_pct")
    rows.append(("Volume / mcap", f"{vm:.2f}%" if vm is not None else "—", "derived"))
    liq = inv.ev_get("liq_usd") or inv.ev_get("pool_liq_usd")
    rows.append(("Pool liquidity", _fmt_usd(liq), _src(inv, "liq_usd") or _src(inv, "pool_liq_usd")))
    lf = inv.ev_get("liq_fdv_pct")
    rows.append(("Liquidity / FDV", f"{lf:.2f}%" if lf is not None else "—", "derived"))
    holders = inv.ev_get("total_holders")
    rows.append(("Holders", f"{int(holders):,}" if holders else "—", _src(inv, "total_holders")))
    top10 = inv.ev_get("top10_share")
    rows.append(("Top-10 holder share", f"{top10:.1f}%" if top10 is not None else "—",
                 _src(inv, "top10_share")))
    age = inv.ev_get("pool_age_h")
    rows.append(("Pool age", f"{age / 24:.1f} days" if age is not None else "—",
                 _src(inv, "pool_created")))
    first = inv.ev_get("token_first_seen")
    rows.append(("First traded", (first or "")[:10] if first else "—",
                 _src(inv, "token_first_seen")))
    rug = inv.ev_get("rug_score_norm")
    band = inv.ev_get("rug_band")
    rows.append(("RugCheck score (0-100, lower = safer)",
                 f"{rug:.0f} ({band})" if rug is not None else "—", _src(inv, "rug_score_norm")))
    # a missing value has no source to cite
    return [(label, value, src if value != "—" else "—") for label, value, src in rows]


def _verdict_line(inv):
    return {"PASS": "No material red flag found.",
            "CAUTION": "Real concerns — read the flags.",
            "HIGH RISK": "Serious red flags — stay away unless you can disprove one."}[inv.verdict]


def md_to_html(md):
    """Compact Markdown -> HTML for the small subset our memos emit:
    #/## headers, tables, **bold**, `code`, [links](url), bullet lists, hr."""
    import re
    out, in_list, in_table = [], False, False

    def inline(s):
        s = _html.escape(s)
        s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"_([^_]+)_", r"<em>\1</em>", s)
        s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
        s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"<a href='\2'>\1</a>", s)
        return s

    for line in md.split("\n"):
        if line.startswith("|") and line.endswith("|"):
            cells = [inline(c.strip()) for c in line.strip("|").split("|")]
            if all(set(c) <= set("-: ") for c in cells):
                continue  # separator row
            if not in_table:
                out.append("<table>")
                in_table = True
                header_done = False
            tag = "th" if not header_done else "td"
            header_done = True
            out.append("<tr>" + "".join(f"<{tag}>{c}</{tag}>" for c in cells) + "</tr>")
            continue
        if in_table:
            out.append("</table>")
            in_table = False
        if line.startswith("# "):
            out.append(f"<h1>{inline(line[2:])}</h1>")
        elif line.startswith("## "):
            out.append(f"<h2>{inline(line[3:])}</h2>")
        elif line.startswith("- "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{inline(line[2:])}</li>")
        elif line.strip() == "---":
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append("<hr>")
        elif line.strip():
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<p>{inline(line)}</p>")
    if in_list:
        out.append("</ul>")
    if in_table:
        out.append("</table>")
    return "\n".join(out)


def render_memo(inv):
    title = f"Due-diligence memo: {inv.name or inv.query} ({inv.symbol or '?'})"
    rows = _key_numbers(inv)
    dangers = [s for s in inv.signals if s.level == "danger"]
    warns = [s for s in inv.signals if s.level == "warn"]
    goods = [s for s in inv.signals if s.level == "good"]
    infos = [s for s in inv.signals if s.level == "info"]
    peers = inv.ev_get("peers") or []

    # ---- Markdown --------------------------------------------------------
    md = [f"# {title}", "",
          f"**Verdict: {inv.verdict} — {inv.score}/100.** {_verdict_line(inv)}",
          "", inv.summary, "",
          f"_Investigated {inv.started_at}; took {inv.duration_s:.1f}s. "
          "Not financial advice — research only._", "",
          "## Key numbers", "",
          "| Metric | Value | Source |",
          "|---|---|---|"]
    for label, value, src in rows:
        md.append(f"| {label} | {value} | {src or '—'} |")
    md.append("")
    if dangers:
        md += ["## Red flags", ""]
        for s in dangers:
            md.append(f"- **{s.name}** ({s.value}): {s.detail} _[{s.source}]_")
        md.append("")
    if warns:
        md += ["## Concerns", ""]
        for s in warns:
            md.append(f"- **{s.name}** ({s.value}): {s.detail} _[{s.source}]_")
        md.append("")
    if goods:
        md += ["## What looks good", ""]
        for s in goods:
            md.append(f"- **{s.name}** ({s.value}): {s.detail} _[{s.source}]_")
        md.append("")
    if infos:
        md += ["## Context", ""]
        for s in infos:
            md.append(f"- **{s.name}** ({s.value}): {s.detail} _[{s.source}]_")
        md.append("")
    if peers:
        md += ["## Same-category comparables", "",
               "| Token | Price | Market cap | 24h |",
               "|---|---|---|---|"]
        for p in peers:
            md.append(f"| {p['name']} ({p['symbol']}) | {_fmt_usd(p.get('price'))} | "
                      f"{_fmt_usd(p.get('mcap'))} | "
                      f"{p.get('chg24'):+.1f}% |" if p.get('chg24') is not None else
                      f"| {p['name']} ({p['symbol']}) | {_fmt_usd(p.get('price'))} | "
                      f"{_fmt_usd(p.get('mcap'))} | — |")
        md.append("")
    if inv.watch:
        md += ["## What would change the verdict", ""]
        for w in inv.watch:
            md.append(f"- {w}")
        md.append("")
    md += ["## Sources", ""]
    for label, at in inv.sources:
        md.append(f"- {label} — fetched {at}")
    if inv.errors:
        md += ["", "## Gaps (data that could not be fetched)", ""]
        for e in inv.errors:
            md.append(f"- {e}")
    md += ["", "---",
           "_Data by [CoinGecko API](https://www.coingecko.com/en/api) and "
           "[GeckoTerminal](https://www.geckoterminal.com/) (CoinGecko onchain), "
           "security data by [RugCheck](https://rugcheck.xyz), holder data by "
           "[Solana RPC](https://docs.solana.com/api/http)._"]

    # ---- HTML ------------------------------------------------------------
    esc = _html.escape
    h = [f"<h1>{esc(title)}</h1>",
         f"<div class='verdict {inv.verdict.lower().replace(' ', '-')}'><strong>Verdict: "
         f"{inv.verdict} — {inv.score}/100.</strong> {esc(_verdict_line(inv))}</div>",
         f"<p>{esc(inv.summary)}</p>",
         f"<p class='meta'>Investigated {esc(inv.started_at)}; took {inv.duration_s:.1f}s. "
         "Not financial advice — research only.</p>",
         "<h2>Key numbers</h2>",
         "<table><tr><th>Metric</th><th>Value</th><th>Source</th></tr>"]
    for label, value, src in rows:
        h.append(f"<tr><td>{esc(label)}</td><td>{esc(value)}</td><td>{esc(src or '—')}</td></tr>")
    h.append("</table>")

    def _section(heading, items):
        if not items:
            return []
        out = [f"<h2>{heading}</h2>", "<ul>"]
        for s in items:
            out.append(f"<li><strong>{esc(s.name)}</strong> ({esc(s.value)}): "
                       f"{esc(s.detail)} <em>[{esc(s.source)}]</em></li>")
        out.append("</ul>")
        return out

    h += _section("Red flags", dangers)
    h += _section("Concerns", warns)
    h += _section("What looks good", goods)
    h += _section("Context", infos)
    if peers:
        h += ["<h2>Same-category comparables</h2>",
              "<table><tr><th>Token</th><th>Price</th><th>Market cap</th><th>24h</th></tr>"]
        for p in peers:
            chg = f"{p.get('chg24'):+.1f}%" if p.get('chg24') is not None else "—"
            h.append(f"<tr><td>{esc(str(p['name']))} ({esc(str(p['symbol']))})</td>"
                     f"<td>{esc(_fmt_usd(p.get('price')))}</td>"
                     f"<td>{esc(_fmt_usd(p.get('mcap')))}</td><td>{esc(chg)}</td></tr>")
        h.append("</table>")
    if inv.watch:
        h += ["<h2>What would change the verdict</h2>", "<ul>"]
        h += [f"<li>{esc(w)}</li>" for w in inv.watch]
        h.append("</ul>")
    h += ["<h2>Sources</h2>", "<ul>"]
    h += [f"<li>{esc(label)} — fetched {esc(at)}</li>" for label, at in inv.sources]
    h.append("</ul>")
    if inv.errors:
        h += ["<h2>Gaps (data that could not be fetched)</h2>", "<ul>"]
        h += [f"<li>{esc(e)}</li>" for e in inv.errors]
        h.append("</ul>")
    h.append("<hr><p class='meta'>Data by <a href='https://www.coingecko.com/en/api'>"
             "CoinGecko API</a> and <a href='https://www.geckoterminal.com/'>GeckoTerminal</a> "
             "(CoinGecko onchain), security data by <a href='https://rugcheck.xyz'>RugCheck</a>, "
             "holder data by <a href='https://docs.solana.com/api/http'>Solana RPC</a>.</p>")
    return {"markdown": "\n".join(md), "html": "\n".join(h)}
