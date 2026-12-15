"""Tiny stdlib HTTP client: browser UA (Cloudflare-friendly), retries, TTL cache."""
import hashlib
import json
import os
import time
import urllib.error
import urllib.request

DEFAULT_UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")


class HttpError(Exception):
    def __init__(self, status, body=""):
        super().__init__(f"HTTP {status}: {body[:200]}")
        self.status = status
        self.body = body


class Client:
    """GET-only JSON client with per-host politeness delay and in-memory TTL cache."""

    def __init__(self, min_interval=0.0, timeout=25, user_agent=DEFAULT_UA):
        self.min_interval = min_interval
        self.timeout = timeout
        self.user_agent = user_agent
        self._cache = {}          # key -> (expires_at, value)
        self._last_at = {}        # host -> last request time
        self.calls = 0            # count of real network calls (for tests/logs)

    def _wait(self, host):
        if self.min_interval <= 0:
            return
        last = self._last_at.get(host, 0.0)
        dt = time.time() - last
        if dt < self.min_interval:
            time.sleep(self.min_interval - dt)

    def get_json(self, url, ttl=0, headers=None, retries=3):
        key = hashlib.sha256(url.encode()).hexdigest()
        now = time.time()
        if ttl > 0 and key in self._cache:
            exp, val = self._cache[key]
            if now < exp:
                return val
        host = urllib.request.urlparse(url).netloc
        last_err = None
        for attempt in range(retries):
            self._wait(host)
            self._last_at[host] = time.time()
            req = urllib.request.Request(url, headers={
                "User-Agent": self.user_agent,
                "Accept": "application/json",
                **(headers or {}),
            })
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    data = json.loads(r.read().decode())
                self.calls += 1
                if ttl > 0:
                    self._cache[key] = (now + ttl, data)
                return data
            except urllib.error.HTTPError as e:
                body = e.read().decode(errors="replace")[:500]
                last_err = HttpError(e.code, body)
                if e.code == 429 or e.code >= 500:
                    time.sleep(min(2 ** attempt * 2, 16))
                    continue
                raise last_err
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
                last_err = e
                time.sleep(min(2 ** attempt * 2, 16))
        raise last_err


def base58ish(s):
    """True if the string looks like a Solana base58 address (no 0, O, I, l)."""
    if not (26 <= len(s) <= 44):
        return False
    return all(c in "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz" for c in s)
