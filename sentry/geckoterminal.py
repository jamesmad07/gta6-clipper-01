"""GeckoTerminal public REST (api.geckoterminal.com/api/v2) — no key required.

CoinGecko's onchain product: Solana token info, pools (liquidity, price action,
buy/sell flow) and recent trades. This covers the onchain depth that the keyed
CoinGecko onchain endpoints would give, without needing an API key.
Docs: https://www.geckoterminal.com/api
"""
from .http import Client

BASE = "https://api.geckoterminal.com/api/v2"


class GeckoTerminal:
    def __init__(self, client=None):
        self.http = client or Client(min_interval=0.4)

    def token(self, network, address):
        """Token attributes + top pools relationship. network e.g. 'solana'."""
        return self.http.get_json(
            f"{BASE}/networks/{network}/tokens/{address}", ttl=120)

    def token_pools(self, network, address, page=1):
        return self.http.get_json(
            f"{BASE}/networks/{network}/tokens/{address}/pools?page={page}",
            ttl=120)

    def pool_trades(self, network, pool_address, page=1):
        return self.http.get_json(
            f"{BASE}/networks/{network}/pools/{pool_address}/trades?page={page}",
            ttl=60)

    def trending_pools(self, network="solana"):
        return self.http.get_json(
            f"{BASE}/networks/{network}/trending_pools", ttl=300)

    def new_pools(self, network="solana"):
        return self.http.get_json(
            f"{BASE}/networks/{network}/new_pools", ttl=300)
