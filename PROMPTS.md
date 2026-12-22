# The five tasks

We asked each one in plain English in Claude Code, with the Bitquery MCP server connected, on
18 December 2026. One task at a time, and the MCP usage counter read before and after each
(see `usage.py`). The calls, answers and credits are in `results/tasks.json`.

## 1. ETH price and 24-hour range

> What is ETH's price right now, and its 24-hour high, low and DEX volume?

- **First try, 2 calls, 164 credits.** `token_ohlcv` on native ETH on Ethereum. Price, high and low
  were right; volume came back as $8.4M because native-ETH swaps leave out WETH and the other chains.
- **Retry, 3 calls, 215 credits.** `find_currencies` resolves `bid:eth`, then `currency_ohlcv` for the
  24 hourly candles and the latest 1-second tick. Volume about $806M.
- **Check:** `python3 check.py eth` (Coinbase ETH-USD).
- **Ask it this way instead:** "ETH across every chain, using the currency tools."

## 2. Hottest Solana token and its biggest buyers

> Which Solana token had the most DEX volume in the last hour, not counting SOL or stablecoins,
> and who were its five biggest buyers?

- **First try, 3 calls, 93 credits.** `trending_tokens`, then `token_dex_venues` to count the traders
  behind the volume, then `top_traders_by_token`. GTFS, $26.3M in the hour from 77 wallets; the top ten
  each made about 1,520 trades and bought and sold about $1.3M.
- **Check:** `python3 check.py solana-volume Cz3LEhsv5enHmwomeZG5JUcvNU7rRK52oXkkrm3Tpump` (DexScreener) and
  `python3 check.py solana-wallet 9LLNVe5aRNNnL4vTkzJaK4Yh5wLjGGj9MYnVUtViJfze` (Solana RPC).

## 3. Profile an Ethereum wallet

> Who is 0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045, how much ETH does it hold, and who has it
> traded with in the last 30 days?

- **First try, 3 calls, 9 credits.** `labels_for_addresses`, `eth_address_flow_summary`,
  `eth_native_balances`. The label (Vitalik Buterin) and the balance (5.97232205 ETH) were right. The
  top counterparties were spam airdrops and a meme token, ranked by raw token units.
- **Retry, 2 calls, 17 credits.** The flow summary again with `currency=ETH`, and labels for the
  counterparties. Still missed that 122 of the 132 outgoing transfers were ENS.
- **Check:** `python3 check.py wallet 0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045` (Ethereum RPC, Blockscout).
- **Ask it this way instead:** "Count transfers by token, then rank counterparties for each token."

## 4. Trace the Bybit hack

> Trace the ETH stolen in the Bybit hack: where did it go in the first two hops?

- **First try, 2 calls, 4 credits.** `labels_for_addresses` on
  0x47666Fab8bd0Ac7003bce3f5C3585383F09486E2, then `flow_graph` for two hops. It kept 10 edges per
  address, so it showed 10 of the 40 wallets that each got 10,000 ETH.
- **Retry, 1 call, 11 credits.** `flow_graph` with `per_node=50`: all 40 wallets, about $1.09 billion.
- **Check:** `python3 check.py trace 0x47666Fab8bd0Ac7003bce3f5C3585383F09486E2` (Blockscout).

## 5. Largest BTC positions on Hyperliquid

> Which five accounts hold the largest BTC positions on Hyperliquid, and at what price does each get
> liquidated?

- **First try, 1 call, 2 credits.** `hyperliquid_largest_positions`. Right accounts, sizes and entries,
  but no liquidation price: no tool returns one.
- **Retry, 5 calls, 12 credits.** `hyperliquid_trader_portfolio` for each account's value and
  maintenance margin, then Hyperliquid's liquidation formula. Four of five within 1% of Hyperliquid's
  own figure; the largest long was 22% off.
- **Check:** `python3 check.py hyperliquid 0x5d2822d7cf7f3aeefa3b92826645b5838b75caca 0x7fdafde5cfb5465924316eced2d3715494c517d1 0x3ff54fd26855db3758d0b5ae7aed47440c47f705 0x218a65e21eddeece7a9df38c6bbdd89f692b7da2 0xca4903c207a0df58bf37d4bc8bbc5210726f53c8`
