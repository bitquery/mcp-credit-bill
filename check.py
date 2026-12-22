#!/usr/bin/env python3
"""Checks the five MCP answers against free outside sources.

Each command fetches the same figure the agent gave, from a source that is not Bitquery,
and prints both. Python standard library only; no key needed.

  python3 check.py eth                      Task 1: ETH price, 24-hour high and low (Coinbase)       ~2 s
  python3 check.py solana-volume MINT       Task 2: a Solana token's last-hour DEX volume (DexScreener) ~2 s
  python3 check.py solana-wallet ADDRESS    Task 2: one wallet's transactions in the last hour (Solana RPC) ~10 s
  python3 check.py wallet ADDRESS           Task 3: ETH balance and 30 days of token transfers (Ethereum RPC, Blockscout) ~15 s
  python3 check.py trace ADDRESS            Task 4: every large ETH transfer out of an address (Blockscout) ~5 s
  python3 check.py hyperliquid ADDRESS ...  Task 5: open BTC position and liquidation price (Hyperliquid API) ~2 s per wallet

Results also go to results/check-<command>.json.
"""
import json, os, sys, time, urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "Mozilla/5.0 (mcp-credit-bill checker)", "Accept": "application/json"}
T0 = time.time()


def say(msg):
    print(f"[{time.time() - T0:5.1f}s] {msg}", flush=True)


def get(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30))


def post(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                 headers={**UA, "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=30))


def save(name, data):
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    with open(os.path.join(HERE, "results", f"check-{name}.json"), "w") as f:
        json.dump(data, f, indent=1)


def eth():
    end = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    start = end - timedelta(hours=24)
    say("1/2 Coinbase ETH-USD hourly candles, last 24 hours")
    c = get("https://api.exchange.coinbase.com/products/ETH-USD/candles?granularity=3600"
            f"&start={start:%Y-%m-%dT%H:%M:%SZ}&end={end:%Y-%m-%dT%H:%M:%SZ}")
    say("2/2 Coinbase ETH-USD ticker")
    t = get("https://api.exchange.coinbase.com/products/ETH-USD/ticker")
    out = {"price": float(t["price"]), "time": t["time"], "high_24h": max(x[2] for x in c),
           "low_24h": min(x[1] for x in c), "candles": len(c)}
    save("eth", out)
    print(f"\nCoinbase ETH-USD at {t['time'][:19]} UTC: price ${out['price']:,.2f}, "
          f"24-hour high ${out['high_24h']:,.2f}, low ${out['low_24h']:,.2f}")
    print("Compare with the agent's price, high and low. Coinbase volume is one exchange, not DEX volume.")


def solana_volume(mint):
    say(f"1/1 DexScreener pools for {mint}")
    d = get(f"https://api.dexscreener.com/latest/dex/tokens/{mint}")
    pairs = d.get("pairs") or []
    vol = sum((p.get("volume") or {}).get("h1") or 0 for p in pairs)
    save("solana-volume", {"mint": mint, "pools": len(pairs), "volume_usd_h1": vol})
    print(f"\nDexScreener, {len(pairs)} pools: ${vol:,.0f} traded in the last hour.")


def solana_wallet(addr):
    rpc = "https://api.mainnet-beta.solana.com"
    since = time.time() - 3600
    sigs, before = [], None
    for page in range(1, 6):
        say(f"page {page}: getSignaturesForAddress (1,000 per page, public RPC)")
        p = {"limit": 1000, **({"before": before} if before else {})}
        res = post(rpc, {"jsonrpc": "2.0", "id": 1, "method": "getSignaturesForAddress", "params": [addr, p]}).get("result") or []
        if not res:
            break
        sigs += res
        before = res[-1]["signature"]
        if (res[-1].get("blockTime") or 0) < since:
            break
        time.sleep(1)
    ok = [s for s in sigs if (s.get("blockTime") or 0) >= since and not s.get("err")]
    save("solana-wallet", {"address": addr, "successful_last_hour": len(ok)})
    print(f"\n{addr} signed {len(ok):,} successful transactions in the last hour.")
    print("One transaction can hold several swaps, so this can be below the agent's trade count.")


def wallet(addr):
    say("1/2 ETH balance from a public Ethereum RPC")
    bal = int(post("https://ethereum-rpc.publicnode.com",
                   {"jsonrpc": "2.0", "id": 1, "method": "eth_getBalance", "params": [addr, "latest"]})["result"], 16) / 1e18
    since = (datetime.now(timezone.utc) - timedelta(days=30)).strftime("%Y-%m-%d")
    say(f"2/2 Blockscout token transfers since {since} (50 per page)")
    url = f"https://eth.blockscout.com/api/v2/addresses/{addr}/token-transfers"
    items, params = [], ""
    for page in range(1, 21):
        d = get(url + params)
        items += d["items"]
        if not d.get("next_page_params") or items[-1]["timestamp"] < since:
            break
        params = "?" + "&".join(f"{k}={v}" for k, v in d["next_page_params"].items())
        time.sleep(0.5)
    a = addr.lower()
    win = [i for i in items if i["timestamp"] >= since]
    out = [i for i in win if i["from"]["hash"].lower() == a]
    inn = [i for i in win if i["to"]["hash"].lower() == a]
    res = {"eth": bal, "since": since, "out": len(out), "out_receivers": len({i["to"]["hash"].lower() for i in out}),
           "in": len(inn), "in_senders": len({i["from"]["hash"].lower() for i in inn}),
           "out_tokens": dict(Counter(i["token"]["symbol"] for i in out).most_common(10))}
    save("wallet", res)
    print(f"\nETH balance: {bal:.8f}")
    print(f"Token transfers since {since}: {res['out']} out to {res['out_receivers']} addresses, "
          f"{res['in']} in from {res['in_senders']}")
    print(f"Tokens sent, by count: {res['out_tokens']}")


def trace(addr):
    say("1/1 Blockscout transactions sent by the address (50 per page)")
    url = f"https://eth.blockscout.com/api/v2/addresses/{addr}/transactions?filter=from"
    items, params = [], ""
    for page in range(1, 21):
        d = get(url + params)
        items += d["items"]
        if not d.get("next_page_params"):
            break
        params = "&" + "&".join(f"{k}={v}" for k, v in d["next_page_params"].items())
        time.sleep(0.5)
    big = [(i["to"]["hash"], int(i["value"]) / 1e18) for i in items
           if i.get("status") == "ok" and i.get("to") and int(i["value"]) >= 10 ** 21]
    res = {"transactions": len(items), "eth_transfers_1000_plus": len(big),
           "eth_total": sum(v for _, v in big), "receivers": len({t for t, _ in big})}
    save("trace", res)
    print(f"\n{len(big)} ETH transfers of 1,000 ETH or more, {res['eth_total']:,.0f} ETH in all, "
          f"to {res['receivers']} addresses.")


def hyperliquid(addrs):
    rows = []
    for n, a in enumerate(addrs, 1):
        say(f"{n}/{len(addrs)} Hyperliquid clearinghouseState for {a}")
        d = post("https://api.hyperliquid.xyz/info", {"type": "clearinghouseState", "user": a})
        for p in d["assetPositions"]:
            q = p["position"]
            if q["coin"] == "BTC":
                rows.append({"trader": a, "size": float(q["szi"]), "entry": float(q["entryPx"]),
                             "liquidation": float(q["liquidationPx"]) if q.get("liquidationPx") else None,
                             "value_usd": float(q["positionValue"])})
    save("hyperliquid", rows)
    print()
    for r in rows:
        liq = f"${r['liquidation']:,.0f}" if r["liquidation"] else "none"
        print(f"{r['trader']}  {r['size']:>12,.2f} BTC  entry ${r['entry']:,.1f}  liquidation {liq}")


if __name__ == "__main__":
    cmds = {"eth": (eth, 0), "solana-volume": (solana_volume, 1), "solana-wallet": (solana_wallet, 1),
            "wallet": (wallet, 1), "trace": (trace, 1), "hyperliquid": (hyperliquid, -1)}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        sys.exit(__doc__)
    fn, nargs = cmds[sys.argv[1]]
    args = sys.argv[2:]
    if nargs == 0:
        fn()
    elif nargs == 1:
        if not args:
            sys.exit(__doc__)
        fn(args[0])
    else:
        if not args:
            sys.exit(__doc__)
        fn(args)
