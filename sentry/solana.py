"""Solana JSON-RPC — real onchain reads, keyless public endpoints.

Used for: holder concentration (getTokenLargestAccounts), mint/freeze authority
(parsed from the mint account), token supply, wallet holdings
(getTokenAccountsByOwner).

Public endpoints are shared and rate-limited (this VM's egress sees 429/403
regularly), so every method here degrades gracefully: it returns None instead
of raising when all endpoints fail, and the investigator falls back to
RugCheck/GeckoTerminal for the same facts. Pass SOLANA_RPC_URL to pin an
endpoint (e.g. a personal Helius/QuickNode URL).
"""
import base64
import json
import os
import struct
import urllib.error
import urllib.request

ENDPOINTS = [
    os.environ.get("SOLANA_RPC_URL", ""),
    "https://api.mainnet-beta.solana.com",
    "https://solana-rpc.publicnode.com",
    "https://rpc.ankr.com/solana",
]
ENDPOINTS = [e for e in ENDPOINTS if e]

BASE58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def _post(url, method, params, timeout=15):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method,
                       "params": params}).encode()
    req = urllib.request.Request(url, data=body, headers={
        "Content-Type": "application/json",
        "User-Agent": "LongtailSentry/0.1",
    })
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def rpc_call(method, params):
    """Try each endpoint; return the `result` or None if all fail."""
    for url in ENDPOINTS:
        try:
            d = _post(url, method, params)
        except (urllib.error.HTTPError, urllib.error.URLError,
                TimeoutError, json.JSONDecodeError, OSError):
            continue
        if isinstance(d, dict) and "result" in d and d["result"] is not None:
            return d["result"]
    return None


def largest_accounts(mint, limit=20):
    """-> list of {address, amount, decimals, uiAmount} or None."""
    r = rpc_call("getTokenLargestAccounts", [mint])
    if not r:
        return None
    return r.get("value")


def token_supply(mint):
    """-> (amount_int, decimals) or None."""
    r = rpc_call("getTokenSupply", [mint])
    if not r:
        return None
    v = r.get("value") or {}
    try:
        return int(v["amount"]), int(v["decimals"])
    except (KeyError, TypeError, ValueError):
        return None


def parse_mint_account(data_b64):
    """Parse an SPL Token mint account.

    Layout: mint_authority COption (u32 option + 32-byte pubkey) @0,
    supply u64 @36, decimals u8 @44, is_initialized u8 @45,
    freeze_authority COption @46 (option + 32-byte pubkey).
    Returns {mint_authority, freeze_authority, supply, decimals} with
    authorities as base58 strings or None when renounced.
    """
    raw = base64.b64decode(data_b64)
    if len(raw) < 82:
        return None
    mint_opt = struct.unpack_from("<I", raw, 0)[0]
    mint_auth = _b58(raw[1:33]) if mint_opt == 1 else None
    supply = struct.unpack_from("<Q", raw, 36)[0]
    decimals = raw[44]
    freeze_opt = struct.unpack_from("<I", raw, 46)[0]
    freeze_auth = _b58(raw[47:79]) if freeze_opt == 1 else None
    return {"mint_authority": mint_auth, "freeze_authority": freeze_auth,
            "supply": supply, "decimals": decimals}


def _b58(data: bytes) -> str:
    """Base58 encode (Bitcoin alphabet)."""
    n = int.from_bytes(data, "big")
    s = ""
    while n > 0:
        n, r = divmod(n, 58)
        s = BASE58[r] + s
    pad = 0
    for b in data:
        if b == 0:
            pad += 1
        else:
            break
    return "1" * pad + s


def mint_info(mint):
    """-> parse_mint_account() dict, or None if RPC unavailable."""
    r = rpc_call("getAccountInfo", [mint, {"encoding": "base64"}])
    if not r:
        return None
    v = r.get("value") or {}
    data = v.get("data") or []
    if not data:
        return None
    try:
        return parse_mint_account(data[0])
    except Exception:
        return None


def wallet_token_accounts(owner, program="TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"):
    """-> list of {mint, amount, decimals, uiAmount} for a wallet, or None."""
    r = rpc_call("getTokenAccountsByOwner", [
        owner, {"programId": program}, {"encoding": "jsonParsed"}])
    if not r:
        return None
    out = []
    for item in r.get("value") or []:
        info = ((item.get("account") or {}).get("data") or {}).get("parsed", {}).get("info") or {}
        amt = info.get("tokenAmount") or {}
        if float(amt.get("uiAmount") or 0) <= 0:
            continue
        out.append({"mint": info.get("mint"), "amount": amt.get("amount"),
                    "decimals": amt.get("decimals"),
                    "uiAmount": float(amt.get("uiAmount") or 0)})
    return out
