"""Optional LLM driver (OpenAI-compatible chat completions, stdlib only).

The LLM NEVER produces numbers: it only writes prose, and only from the
evidence the pipeline already gathered. Every figure the memo shows comes from
the deterministic pipeline; the LLM's paragraph is checked before use — if it
contains a $ or % figure that is not in the evidence, the paragraph is dropped
and the deterministic memo stands alone. That is the anti-hallucination guard.

Configure with env vars (see .env.example):
  LLM_BASE_URL  e.g. https://router.vapinetwork.ai/v1 (vAPI Router) or
                https://openrouter.ai/api/v1 or https://api.groq.com/openai/v1
  LLM_API_KEY   your key for that endpoint (never committed)
  LLM_MODEL     e.g. 0g/glm-5.3, meta-llama/llama-3.1-8b-instruct:free, ...

No key configured -> the agent runs fully in deterministic mode.
"""
import json
import os
import re
import urllib.error
import urllib.request


class LLM:
    def __init__(self, base_url=None, api_key=None, model=None):
        self.base_url = (base_url or os.environ.get("LLM_BASE_URL", "")).rstrip("/")
        self.api_key = api_key or os.environ.get("LLM_API_KEY", "")
        self.model = model or os.environ.get("LLM_MODEL", "")

    def available(self):
        return bool(self.base_url and self.api_key and self.model)

    def chat(self, messages, temperature=0.2, max_tokens=800):
        body = json.dumps({
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }).encode()
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions", data=body,
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {self.api_key}"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                d = json.loads(r.read().decode())
            return (d.get("choices") or [{}])[0].get("message", {}).get("content", "")
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"LLM HTTP {e.code}: {e.read().decode()[:300]}")

    # -- agent roles ---------------------------------------------------------
    def parse_question(self, text):
        """Natural-language input -> {"query": str, "mode": "token"|"wallet"}."""
        sys = ("You extract the investigation target from a user message. "
               "Reply with JSON only: {\"query\": \"...\", \"mode\": \"token\"|\"wallet\"}. "
               "mode is 'wallet' only when the message contains a Solana wallet address "
               "to check holdings; otherwise 'token'. query is the ticker, coin name, "
               "or mint address for a token, or the wallet address for a wallet.")
        out = self.chat([{"role": "system", "content": sys},
                         {"role": "user", "content": text}],
                        temperature=0.0, max_tokens=800)
        m = re.search(r"\{.*\}", out, re.S)
        return json.loads(m.group(0)) if m else {"query": text.strip(), "mode": "token"}

    def enhance_memo(self, inv, rendered):
        """Write the 'Analyst take' prose section from the evidence only."""
        ev_lines = []
        for k, (v, src) in sorted(inv.evidence.items()):
            if isinstance(v, (list, dict)) or v is None:
                continue
            ev_lines.append(f"- {k}: {v} (source: {src})")
        signals = "\n".join(
            f"- [{s.level}] {s.name}: {s.value} — {s.detail}" for s in inv.signals)
        sys = ("You are a crypto research analyst. Write a 2-3 sentence 'Analyst take' "
               "about this token, in plain English, based ONLY on the evidence below. "
               "RULES: do not introduce any number, percentage or dollar figure that is "
               "not in the evidence — refer to figures by name instead (e.g. 'the top-10 "
               "holder share'). Do not recommend buying or selling. Be specific about "
               "what the evidence does and does not prove.")
        user = (f"Token: {inv.name} ({inv.symbol})\nVerdict: {inv.verdict} {inv.score}/100\n"
                f"Summary: {inv.summary}\n\nEvidence:\n" + "\n".join(ev_lines) +
                f"\n\nSignals:\n{signals}")
        text = self.chat([{"role": "system", "content": sys},
                          {"role": "user", "content": user}],
                         temperature=0.3, max_tokens=1500).strip()
        if not text:
            return rendered["markdown"], rendered["html"]
        if _contains_new_number(text, _evidence_numbers(inv)):
            # Guard tripped: LLM invented a figure. Drop its paragraph.
            return rendered["markdown"], rendered["html"]
        md = rendered["markdown"].replace(
            "\n## Key numbers",
            f"\n## Analyst take (AI-written, figures from the table below)\n\n{text}\n\n## Key numbers",
            1)
        html_md = rendered["html"].replace(
            "<h2>Key numbers</h2>",
            f"<h2>Analyst take</h2><p>{_escape(text)}</p><h2>Key numbers</h2>", 1)
        return md, html_md


def _escape(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def _evidence_numbers(inv):
    """All numeric values the memo knows, for the anti-hallucination guard."""
    nums = set()
    for _, (v, _) in inv.evidence.items():
        if isinstance(v, (int, float)):
            nums.add(float(v))
    if inv.score is not None:
        nums.add(float(inv.score))
    for s in inv.signals:
        for m in re.finditer(r"(\d+(?:\.\d+)?)%", s.value or ""):
            nums.add(float(m.group(1)))
    return nums


def _contains_new_number(text, numbers):
    """True if `text` states a money/percent figure absent from `numbers`.

    Only $-prefixed, %-suffixed or K/M/B-suffixed figures are checked — plain
    counts ("2-3 sentences") are prose, not figures. K/M/B are expanded to
    absolute values; a figure matches if any evidence number is within 2%.
    """
    for m in re.finditer(r"\$[\d,]+(?:\.\d+)?\s*[KMB]?|\b\d[\d,]*\.?\d*\s*(?:%|[KMB]\b)",
                         text):
        token = m.group(0).strip()
        is_money = token.startswith("$")
        is_pct = token.endswith("%")
        suffix = None
        if token[-1] in "KMB" and not token.endswith("%"):
            suffix = token[-1]
        num = re.sub(r"[$,%KMB]", "", token).replace(",", "").strip()
        try:
            val = float(num)
        except ValueError:
            continue
        if suffix:
            val *= {"K": 1e3, "M": 1e6, "B": 1e9}[suffix]
        if not (is_money or is_pct or suffix):
            continue
        if not any(abs(val - n) <= max(0.02 * abs(n), 0.1) for n in numbers):
            return True
    return False
