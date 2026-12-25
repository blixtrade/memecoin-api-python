<p align="center">
  <img src="assets/hero.png" alt="Memecoin API Python" width="100%">
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/blixtrade/.github/main/assets/icons/python.svg" alt="python" height="26">&nbsp;&nbsp;<img src="https://raw.githubusercontent.com/blixtrade/.github/main/assets/icons/solana.png" alt="solana" height="26">&nbsp;&nbsp;<img src="https://raw.githubusercontent.com/blixtrade/.github/main/assets/icons/pumpfun.png" alt="pumpfun" height="26">&nbsp;&nbsp;<img src="https://raw.githubusercontent.com/blixtrade/.github/main/assets/icons/ethereum.png" alt="ethereum" height="26">&nbsp;&nbsp;<img src="https://raw.githubusercontent.com/blixtrade/.github/main/assets/icons/base.png" alt="base" height="26">&nbsp;&nbsp;<img src="https://raw.githubusercontent.com/blixtrade/.github/main/assets/icons/bnb.png" alt="bnb" height="26">&nbsp;&nbsp;<img src="https://raw.githubusercontent.com/blixtrade/.github/main/assets/icons/blix.png" alt="blix" height="26">
</p>

<p align="center">
  <a href="https://github.com/blixtrade/memecoin-api-python/stargazers"><img src="https://img.shields.io/github/stars/blixtrade/memecoin-api-python?style=for-the-badge&logo=github&color=14f195&labelColor=0b101b" alt="Stars"></a>
  <a href="https://github.com/blixtrade/memecoin-api-python/actions"><img src="https://img.shields.io/github/actions/workflow/status/blixtrade/memecoin-api-python/test.yml?style=for-the-badge&logo=githubactions&logoColor=white&label=CI&labelColor=0b101b" alt="CI"></a>
  <img src="https://img.shields.io/badge/Dependencies-0-14f195?style=for-the-badge&labelColor=0b101b" alt="0 Dependencies">
  <img src="https://img.shields.io/badge/Python-%E2%89%A53.9-3776AB?style=for-the-badge&logo=python&logoColor=white&labelColor=0b101b" alt="Python">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-38bdf8?style=for-the-badge&labelColor=0b101b" alt="MIT"></a>
</p>

<p align="center">
  <b><a href="https://blixtrade.github.io">🌐 Live Web Scanner</a></b> ·
  <b><a href="https://github.com/blixtrade">🛠️ All 45+ Blix Trade Tools</a></b> ·
  <b><a href="https://blixvip.com/?utm_source=github&utm_medium=memecoin-api-python">⚡ Open BLIX (0% Fees)</a></b> ·
  <b><a href="https://github.com/blixtrade/memecoin-api-python/issues">🤝 Good First Issues</a></b>
</p>

---

Python client for **[memecoinapi.com](https://memecoinapi.com)**: 88 endpoints for pump.fun and every memecoin launchpad, standard library only. New launches, bonding curves, graduations, holders, bundles, snipers, dev history, rug and honeypot checks, wallet PnL and trending coins, on Solana, Base, BNB Chain and 80 more chains.

<p>
  <a href="https://memecoinapi.com/keys"><b>Get an API key &rarr;</b></a> &middot; <a href="https://memecoinapi.com/endpoints/">All endpoints</a> &middot; <a href="https://github.com/blixtrade/memecoin-api">JavaScript SDK</a>
</p>

[![PyPI](https://img.shields.io/pypi/v/memecoin-api?color=14f195)](https://pypi.org/project/memecoin-api/) [![CI](https://github.com/blixtrade/memecoin-api-python/actions/workflows/test.yml/badge.svg)](https://github.com/blixtrade/memecoin-api-python/actions/workflows/test.yml) [![GitHub stars](https://img.shields.io/github/stars/blixtrade/memecoin-api-python?style=flat&color=14f195)](https://github.com/blixtrade/memecoin-api-python/stargazers) [![Good first issues](https://img.shields.io/github/issues/blixtrade/memecoin-api-python/good%20first%20issue?label=good%20first%20issues&color=7c3aed)](https://github.com/blixtrade/memecoin-api-python/labels/good%20first%20issue) ![Python 3.9+](https://img.shields.io/badge/python-%E2%89%A53.9-3776AB) ![Dependencies: 0](https://img.shields.io/badge/dependencies-0-2ea44f) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

<p align="center">
  <img src="assets/demo.svg" alt="memecoin-api-python demo" width="820">
</p>

## Try in 5 seconds (no API key needed)

Verify live API connectivity immediately with zero signup:

```python
from memecoin_api import MemecoinAPI

api = MemecoinAPI(key="")
print(api.crypto.status())  # no API key required
```

## Install

```bash
pip install memecoin-api
export MEMECOINAPI_KEY=c2a_your_key
```

## Use it

```python
from memecoin_api import MemecoinAPI

api = MemecoinAPI()   # reads MEMECOINAPI_KEY

launches = api.memecoin.launches(limit=10)["launches"]
mint = launches[0]["mint"]

safety = api.memecoin.safety(mint)            # 0-99 score + reasons
snipers = api.memecoin.first_buyers(mint, limit=20)
dev = api.memecoin.creator_trades(mint)       # did the dev sell?
holders = api.memecoin.holders_top(mint)
hot = api.memecoin.trending(window="1h", chain="solana")
prices = api.memecoin.prices(mints=[mint])
```

Every method returns the endpoint's `data` as a dict. Errors raise `MemecoinAPIError` with `status` and `code`; network failures use code `network_error` and timeouts use `timeout` with `status` `None`. Method names match the [endpoint list](https://memecoinapi.com/endpoints/) with dashes as underscores.

## Works with

pandas, Jupyter, trading bots, Telegram and Discord bots, Django, FastAPI. No requests, no aiohttp: just the standard library.

## More tools on the same API

- [memecoin-api](https://github.com/blixtrade/memecoin-api)
- [pumpfun-new-tokens](https://github.com/blixtrade/pumpfun-new-tokens)
- [memecoin-safety-score](https://github.com/blixtrade/memecoin-safety-score)
- [pumpfun-bonding-curve](https://github.com/blixtrade/pumpfun-bonding-curve)
- [memecoin-bundle-checker](https://github.com/blixtrade/memecoin-bundle-checker)
- [pumpfun-sniper-checker](https://github.com/blixtrade/pumpfun-sniper-checker)
- [pumpfun-dev-checker](https://github.com/blixtrade/pumpfun-dev-checker)
- [memecoin-trending](https://github.com/blixtrade/memecoin-trending)
- [memecoin-holders](https://github.com/blixtrade/memecoin-holders)
- [memecoin-honeypot-checker](https://github.com/blixtrade/memecoin-honeypot-checker)
- [pumpfun-graduation-tracker](https://github.com/blixtrade/pumpfun-graduation-tracker)
- [pumpfun-stream](https://github.com/blixtrade/pumpfun-stream)
- [memecoin-wallet-pnl](https://github.com/blixtrade/memecoin-wallet-pnl)
- [memecoin-price](https://github.com/blixtrade/memecoin-price)
- [pumpfun-creator-fees](https://github.com/blixtrade/pumpfun-creator-fees)
- [memecoin-launchpad-tracker](https://github.com/blixtrade/memecoin-launchpad-tracker)

## Contributing

Zero runtime dependencies and a fast offline test suite (`python -m unittest discover -s tests` — no API key required).

- Browse open **[good first issues](https://github.com/blixtrade/memecoin-api-python/labels/good%20first%20issue)** or **[all open Blix Trade issues](https://github.com/search?q=org%3Ablixtrade+is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22&type=issues)**.
- Comment on an issue to claim it, then open a PR (see [CONTRIBUTING.md](https://github.com/blixtrade/.github/blob/main/CONTRIBUTING.md)).
- Merged PR contributors are credited in release notes, listed on the [@blixtrade org profile](https://github.com/blixtrade), and invited as community org members.


## Multi-Chain Rug Checkers from Blix Trade

Free, zero-dependency, zero-API-key rug pull & honeypot scanners across major chains:

| Tool | Chains & Checks |
|---|---|
| [**multichain-rug-checker**](https://github.com/blixtrade/multichain-rug-checker) | Universal 15+ chain scanner (ETH, BNB, Base, Arbitrum, Optimism, Polygon, Avalanche, Robinhood Chain, Solana, Sui, TON) |
| [**bnb-rug-checker**](https://github.com/blixtrade/bnb-rug-checker) | BNB Smart Chain (BSC / BEP-20) & Four.meme honeypot simulation, buy/sell taxes, mint, proxy & LP lock |
| [**robinhood-rug-checker**](https://github.com/blixtrade/robinhood-rug-checker) | Robinhood Chain (Mainnet 4663 & Testnet 46630) direct RPC bytecode disassembly, EIP-1967 proxy & holders |
| [**solana-rug-checker**](https://github.com/blixtrade/solana-rug-checker) | Solana & pump.fun authorities, Token-2022 traps, holders, liquidity, `--batch-file` & `--csv` |
| [**base-rug-checker**](https://github.com/blixtrade/base-rug-checker) | Base (Chain ID 8453) Clanker, Virtuals, Aerodrome & Uniswap honeypot & rug scanner |
| [**eth-rug-checker**](https://github.com/blixtrade/eth-rug-checker) | Ethereum Mainnet (ERC-20) & Uniswap honeypot simulation, taxes & LP lock scanner |

## License

MIT. Not affiliated with pump.fun or any launchpad named here. Nothing here is financial advice.
