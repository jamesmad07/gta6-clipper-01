"""Longtail Sentry web server (Python stdlib only).

  python3 server.py [--port 8000]

Routes:
  GET /                          the single-page UI (web/index.html)
  GET /api/config                {llm_available: bool}
  GET /api/investigate?q=...     SSE stream: {"step": ...} events, then a final
                                 {"done": true, "verdict", "score", "memo_html",
                                  "memo_md", "summary", "duration_s", "errors"}
  GET /api/wallet?address=...    JSON wallet report + rendered memo html
  GET /api/trending              trending coins (CoinGecko) for the UI chips

No keys required. Set LLM_BASE_URL / LLM_API_KEY / LLM_MODEL to enable the
optional LLM "Analyst take" (see .env.example).
"""
import argparse
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from sentry.investigate import investigate
from sentry.llm import LLM
from sentry.memo import md_to_html
from sentry.wallet import investigate_wallet, wallet_memo

ROOT = os.path.dirname(os.path.abspath(__file__))
LLM_OBJ = LLM()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _json(self, obj, status=200):
        body = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path, ctype):
        try:
            with open(path, "rb") as f:
                body = f.read()
        except FileNotFoundError:
            self.send_response(404)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        path, qs = parsed.path, parse_qs(parsed.query)

        if path == "/":
            return self._send_file(os.path.join(ROOT, "web", "index.html"), "text/html")
        if path == "/api/config":
            return self._json({"llm_available": LLM_OBJ.available()})
        if path == "/api/trending":
            try:
                from sentry.coingecko import CoinGecko
                tr = CoinGecko().trending()
                coins = [{"id": (c.get("item") or {}).get("id"),
                          "symbol": (c.get("item") or {}).get("symbol"),
                          "name": (c.get("item") or {}).get("name")}
                         for c in tr.get("coins", [])[:8]]
                return self._json({"coins": coins})
            except Exception as e:
                return self._json({"error": str(e)}, status=502)
        if path == "/api/wallet":
            address = (qs.get("address") or [""])[0].strip()
            if not address:
                return self._json({"error": "address is required"}, status=400)
            w = investigate_wallet(address)
            return self._json({**w, "memo_html": md_to_html(wallet_memo(w))})
        if path == "/api/investigate":
            q = (qs.get("q") or [""])[0].strip()
            if not q:
                return self._json({"error": "q is required"}, status=400)
            use_llm = (qs.get("llm") or ["0"])[0] == "1" and LLM_OBJ.available()
            return self._stream_investigation(q, use_llm)
        self.send_response(404)
        self.end_headers()

    def _stream_investigation(self, q, use_llm):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.end_headers()

        def emit(obj):
            try:
                self.wfile.write(f"data: {json.dumps(obj)}\n\n".encode())
                self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                pass

        def progress(step):
            emit({"step": step})

        try:
            inv = investigate(q, progress=progress,
                              llm=LLM_OBJ if use_llm else None)
            emit({"done": True, "name": inv.name, "symbol": inv.symbol,
                  "mint": inv.mint, "verdict": inv.verdict, "score": inv.score,
                  "summary": inv.summary, "memo_html": inv.memo_html,
                  "memo_md": inv.memo_md, "duration_s": round(inv.duration_s, 1),
                  "errors": inv.errors, "llm_used": use_llm})
        except Exception as e:
            emit({"done": True, "error": str(e)})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--host", default="127.0.0.1")
    args = ap.parse_args()
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Longtail Sentry running at http://{args.host}:{args.port} "
          f"(LLM {'enabled' if LLM_OBJ.available() else 'not configured — deterministic mode'})")
    print("Press Ctrl+C to stop.")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
