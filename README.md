# ZeroTrade Offline Risk and Replay

An **experimental, offline subset** reconstructed from an April 2026 ZeroTrade project backup. It evaluates synthetic order descriptions against deterministic example risk rules and builds text summaries of supplied replay steps. It has no exchange or broker connection, market-data feed, account access, keys, network client, order execution or paper-fill simulator. It is not the complete ZeroTrade system. Inputs, prices and outcomes are supplied by the caller; the code does not validate them against real markets.

The original project is a broader, incomplete scaffold. These files are adapted from its Python common contracts, risk checks and replay summary service. The public subset changes package initialization, rejects non-finite, negative and invalid example numeric inputs, refuses `LIVE` mode even if a caller marks it as armed, and marks live orders, market data, execution and remote uplink unavailable in its capabilities. File-by-file recovery hashes remain in a private source ledger. This edition does not assert that the original project was MIT-licensed; this is an additional MIT grant for the author-owned recovered and newly written code in this subset. External contributions, if any, retain their own rights. No third-party source code is deliberately bundled; Python itself has its own licence.

## Test offline

Python 3.12 or newer; no third-party packages or network access are required:

```sh
python -m unittest discover -s tests -p 'test_*.py'
```

The tests cover example risk outcomes, mode separation, live-mode rejection, invalid and non-finite numeric input, stale data, kill switch, and replay summaries. All use synthetic examples. Passing them does not establish that these checks are complete or financially appropriate. This code is educational research material; do not connect it to live orders, use its approval as evidence of safety, or infer profit or loss performance from a replay summary.

## Limitations

This subset does not check the accuracy of input data, market data freshness at the source, real balances, order quantity and price consistency, live venue execution, data feeds or broker settlement. It is not a production security boundary or financial advice. The bundled example thresholds are inherited development defaults, not recommendations. Some original project files and account-specific configuration are intentionally omitted; do not infer functionality outside this directory.

## Licence

The author's original code here is available under [MIT](LICENSE). Other separately owned material retains its own licence. No secrets, private account data or market datasets are included.
