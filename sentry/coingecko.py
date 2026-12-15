"""CoinGecko REST — public tier by default, Pro/Analyst tier when a key is set.

With COINGECKO_API_KEY (see .env.example) the client switches to the Pro host
(pro-api.coingecko.com) and sends the key header: much higher rate limits and
Pro-only endpoints. Without a key it stays on the free public host.
Docs: https://docs.coingecko.com/
"""
import os

from .http import Client

PUBLIC_BASE = "https://api.coingecko.com/api/v3"
PRO_BASE = "https://pro-api.coingecko.com/api/v3"


class CoinGecko:
    def __init__(self, client=None):
        # ~1.2s between calls: polite on the free public tier.
        self.http = client or Client(min_interval=1.2)
        self.api_key = os.environ.get("COINGECKO_API_KEY", "").strip()
        self.base = PRO_BASE if self.api_key else PUBLIC_BASE
        self.headers = {"x-cg-pro-api-key": self.api_key} if self.api_key else {}

    def ping(self):
        return self.http.get_json(f"{self.base}/ping", ttl=60, headers=self.headers)

    def search(self, query):
        """-> list of {id, symbol, name, market_cap_rank, thumb}."""
        d = self.http.get_json(f"{self.base}/search?query={query}", ttl=600,
                               headers=self.headers)
        return d.get("coins", [])

    def coin(self, coin_id):
        """Full coin detail incl. market_data, categories, links, platforms."""
        return self.http.get_json(
            f"{self.base}/coins/{coin_id}?localization=false&tickers=false"
            "&community_data=true&developer_data=false",
            ttl=300, headers=self.headers)

    def simple_price(self, ids, vs="usd"):
        return self.http.get_json(
            f"{self.base}/simple/price?ids={','.join(ids)}&vs_currencies={vs}"
            "&include_24hr_change=true&include_24hr_vol=true&include_market_cap=true",
            ttl=60, headers=self.headers)

    def market_chart(self, coin_id, days=30, vs="usd"):
        return self.http.get_json(
            f"{self.base}/coins/{coin_id}/market_chart?vs_currency={vs}&days={days}",
            ttl=300, headers=self.headers)

    def markets(self, ids=None, category=None, per_page=10):
        q = f"vs_currency=usd&order=market_cap_desc&per_page={per_page}&page=1"
        q += "&sparkline=false&price_change_percentage=24h"
        if ids:
            q += "&ids=" + ",".join(ids)
        if category:
            q += "&category=" + category
        return self.http.get_json(f"{self.base}/coins/markets?{q}", ttl=300,
                                  headers=self.headers)

    def trending(self):
        return self.http.get_json(f"{self.base}/search/trending", ttl=300,
                                  headers=self.headers)

    def categories(self):
        """[{category_id, name}] — maps display names to API ids."""
        return self.http.get_json(f"{self.base}/coins/categories/list", ttl=3600,
                                  headers=self.headers)

    def global_data(self):
        return self.http.get_json(f"{self.base}/global", ttl=600,
                                  headers=self.headers)

    def top_holders(self, coin_id):
        """Top holders for a coin (Pro/Analyst endpoint; None when unavailable).

        Returns the raw payload on success, None on 4xx (not on plan / no
        data) so callers can degrade gracefully. 5xx/429 still raise.
        """
        try:
            return self.http.get_json(
                f"{self.base}/coins/{coin_id}/top_holders",
                ttl=300, headers=self.headers)
        except Exception as e:
            status = getattr(e, "status", None)
            if status and 400 <= status < 500:
                return None
            raise
