# MCP credit bill: five on-chain tasks for Claude or Cursor, and what each cost

Five real tasks asked in plain English through the [Bitquery MCP server](https://bitquery.io/products/bitquery-mcp-server),
with the tool calls each one made, the MCP credits it used, and a check of every answer against a free
outside source. Write-up: [bitquery.io/blog/crypto-mcp-server-claude-credits](https://bitquery.io/blog/crypto-mcp-server-claude-credits).

| Task | Credits | Calls | Right on the first try? |
|---|---|---|---|
| 1. ETH price, 24-hour high, low and volume | 379 | 5 | No: volume $8.4M, real about $806M |
| 2. Hottest Solana token and its biggest buyers | 93 | 3 | Yes |
| 3. Profile Vitalik Buterin's wallet | 26 | 5 | No: spam tokens led the counterparties |
| 4. Trace the Bybit hack, two hops | 15 | 3 | No: 10 of 40 wallets |
| 5. Largest BTC positions on Hyperliquid, with liquidation prices | 14 | 6 | No: no liquidation price |

527 credits and 22 calls in all, run on 18 December 2026. The prompts and what each call returned are in
[PROMPTS.md](PROMPTS.md); every figure is in `results/`.

## What is in the repo

| File | What it does | Time |
|---|---|---|
| `PROMPTS.md` | The five prompts, the calls Claude made, and how to ask each one better | |
| `usage.py` | Reads your account's MCP credits used this billing period | about 1 s |
| `usage.py --wait` | Waits until the counter moves and holds still, after a task | 5 to 8 min |
| `check.py` | Fetches each figure from Coinbase, DexScreener, Solana and Ethereum RPCs, Blockscout or Hyperliquid | 2 to 15 s per check |
| `results/` | Our run: `tasks.json` (calls, answers, credits), `usage-log.csv`, and every check | |

Python 3.9 or newer, standard library only.

## 1. Connect the MCP server

```bash
claude mcp add --transport http bitquery https://mcp.bitquery.io      # Claude Code
codex mcp add bitquery --url https://mcp.bitquery.io                   # OpenAI Codex
```

In Claude.ai, Claude Desktop or ChatGPT, add `https://mcp.bitquery.io` as a custom connector. Cursor and
VS Code have one-click buttons on the [MCP server page](https://bitquery.io/products/bitquery-mcp-server).
Sign in with your Bitquery account in the browser; there is no key to paste. The 7-day trial has 100 MCP credits.

## 2. Measure what a task costs

The usage counter needs your account token, from **account.bitquery.io, Usage API, Copy token**. Save it
without it showing on screen:

```bash
read -rs "T?Paste your Bitquery account token: " && echo "BITQUERY_ACCOUNT_TOKEN=$T" > .env && chmod 600 .env && unset T
```

(In bash, use `read -rsp "Paste your Bitquery account token: " T` for the first part.) `.env` is gitignored.

```bash
python3 usage.py                      # credits used so far this period, about 1 s
# ...ask one task in your MCP client...
python3 usage.py --wait --label task1 # 5 to 8 min: waits for the counter to settle, logs to results/usage-log.csv
```

The counter updates 4 to 7 minutes after a call, so run one task at a time and wait before the next.
If your billing period is shared by a team, a colleague's MCP use lands in the same counter; read it
twice with nothing running first, to see that it holds still.

## 3. Check the answers

```bash
python3 check.py eth
python3 check.py solana-volume Cz3LEhsv5enHmwomeZG5JUcvNU7rRK52oXkkrm3Tpump
python3 check.py wallet 0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045
python3 check.py trace 0x47666Fab8bd0Ac7003bce3f5C3585383F09486E2
python3 check.py hyperliquid 0x218a65e21eddeece7a9df38c6bbdd89f692b7da2
```

Each prints its stages with elapsed seconds, then the figure to compare with the agent's answer.

## Limits

- One account, one day, one client. Other wording can pick other tools and cost more or less.
- Credits are read from a counter that covers the whole billing period, not per call.
- The tools read data only. Nothing here places orders.

## License

MIT
