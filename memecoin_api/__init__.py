"""Python client for memecoinapi.com: every memecoin and crypto endpoint, standard library only."""
import json
import math
import os
import socket
import time
import urllib.error
import urllib.parse
import urllib.request

__all__ = ["MemecoinAPI", "MemecoinAPIError"]
__version__ = "1.0.0"
KEY_URL = "https://memecoinapi.com/keys"


class MemecoinAPIError(Exception):
    def __init__(self, message, status=None, code=None):
        super().__init__(message)
        self.status = status
        self.code = code

    def __repr__(self):
        return f"{type(self).__name__}({self.args[0]!r}, status={self.status!r}, code={self.code!r})"


def _seg(v):
    if v is None or v == "":
        raise MemecoinAPIError("Missing a path value", 400, "missing_param")
    return urllib.parse.quote(str(v), safe="")


_RETRYABLE_STATUSES = frozenset({429, 502, 503, 504})


def _retry_after_delay(headers):
    if not headers:
        return None
    raw = None
    if hasattr(headers, "items"):
        for k, v in headers.items():
            if k.lower() == "retry-after":
                raw = v
                break
    elif hasattr(headers, "get"):
        raw = headers.get("Retry-After")
    if raw is None:
        return None
    try:
        delay = float(str(raw).strip())
    except ValueError:
        return None
    if not math.isfinite(delay) or delay < 0:
        return None
    return delay


class _Client:
    def __init__(self, key, base_url, timeout, retries=0, retry_delay=0.5):
        self.key = key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.retries = max(0, int(retries))
        self.retry_delay = max(0.0, float(retry_delay))

    def request(self, method, path, query=None, body=None, auth=True):
        if auth and not self.key:
            raise MemecoinAPIError("No API key. Make one at " + KEY_URL + " and set MEMECOINAPI_KEY.", 401, "missing_api_key")
        q = {k: (str(v).lower() if isinstance(v, bool) else v) for k, v in (query or {}).items() if v is not None and v != ""}
        url = self.base_url + path + ("?" + urllib.parse.urlencode(q) if q else "")
        data = None
        headers = {"Accept": "application/json", "User-Agent": "memecoin-api-python/" + __version__}
        if self.key:
            headers["Authorization"] = "Bearer " + self.key
        if method == "POST":
            data = json.dumps({k: v for k, v in (body or {}).items() if v is not None}).encode()
            headers["Content-Type"] = "application/json"
        for attempt in range(self.retries + 1):
            req = urllib.request.Request(url, data=data, headers=headers, method=method)
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    return json.loads(r.read().decode()).get("data")
            except urllib.error.HTTPError as e:
                if attempt < self.retries and e.code in _RETRYABLE_STATUSES:
                    delay = _retry_after_delay(getattr(e, "headers", None))
                    if delay is None:
                        delay = self.retry_delay * (2 ** attempt)
                    try:
                        e.close()
                    except Exception:
                        pass
                    time.sleep(delay)
                    continue
                try:
                    err = json.loads(e.read().decode()).get("error", {})
                except Exception:
                    err = {}
                raise MemecoinAPIError(err.get("message") or "HTTP %d" % e.code, e.code, err.get("code")) from None
            except (TimeoutError, socket.timeout) as e:
                raise MemecoinAPIError(str(e) or "Request timed out", status=None, code="timeout") from e
            except urllib.error.URLError as e:
                raise MemecoinAPIError(str(e), status=None, code="network_error") from e


class _Memecoin:
    def __init__(self, c):
        self._c = c

    def recent(self, *, launchpad=None, limit=None):
        """The newest coins on every launchpad (pump.fun, LetsBonk, Bags, Meteora…), newest first.

        Docs: https://memecoinapi.com/endpoints/recent/
        """
        return self._c.request("GET", "/v1/memecoin/recent", query={"launchpad": launchpad, "limit": limit})

    def new_pools(self, *, limit=None):
        """The newest trading pools opened on Solana DEXs and launchpads in the last minutes.

        Docs: https://memecoinapi.com/endpoints/new-pools/
        """
        return self._c.request("GET", "/v1/memecoin/new-pools", query={"limit": limit})

    def launch_rate(self):
        """How many coins pump.fun is launching and graduating per hour right now.

        Docs: https://memecoinapi.com/endpoints/launch-rate/
        """
        return self._c.request("GET", "/v1/memecoin/launch-rate", query={})

    def launch(self, mint):
        """How a pump.fun coin was born: its create transaction, creator's first buy, and who bought in its first blocks.

        Docs: https://memecoinapi.com/endpoints/launch/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/launch", query={})

    def bundles(self, mint):
        """Wallets that bought in the coin's own launch block, and the ones that bought in the two blocks after it.

        Docs: https://memecoinapi.com/endpoints/bundles/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/bundles", query={})

    def first_buyers(self, mint, *, limit=None):
        """The first wallets that bought a pump.fun coin, in order, with what each paid and its % of supply.

        Docs: https://memecoinapi.com/endpoints/first-buyers/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/first-buyers", query={"limit": limit})

    def same_block_buyers(self, mint, *, slots=None):
        """Wallets that bought in the coin's creation block or the next few, with the % of supply each took.

        Docs: https://memecoinapi.com/endpoints/same-block-buyers/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/same-block-buyers", query={"slots": slots})

    def launches(self, *, limit=None, chain=None):
        """The newest coins created on pump.fun: who made each, how far along its launch curve it is, its market cap.

        Docs: https://memecoinapi.com/endpoints/launches/
        """
        return self._c.request("GET", "/v1/memecoin/launches", query={"limit": limit, "chain": chain})

    def graduating(self, *, limit=None, chain=None):
        """Coins 80 %+ through the pump.fun curve (the launch phase before a real pool), launched today, closest first.

        Docs: https://memecoinapi.com/endpoints/graduating/
        """
        return self._c.request("GET", "/v1/memecoin/graduating", query={"limit": limit, "chain": chain})

    def graduated(self, *, limit=None, chain=None):
        """Coins that just finished the pump.fun curve and now trade in a real pool (PumpSwap), newest first.

        Docs: https://memecoinapi.com/endpoints/graduated/
        """
        return self._c.request("GET", "/v1/memecoin/graduated", query={"limit": limit, "chain": chain})

    def stream_recent(self, *, type_=None, limit=None):
        """The stream's last events over plain HTTP: the newest launches or graduations, up to 300.

        Docs: https://memecoinapi.com/endpoints/stream-recent/
        """
        return self._c.request("GET", "/v1/memecoin/stream/recent", query={"type": type_, "limit": limit})

    def curve(self, mint):
        """A coin's bonding curve read from chain: reserves, price, progress, what is left to graduate.

        Docs: https://memecoinapi.com/endpoints/curve/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/curve", query={})

    def curve_progress(self, mint):
        """How far along its bonding curve a coin is, in %, and how much more must be bought to graduate.

        Docs: https://memecoinapi.com/endpoints/curve-progress/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/curve/progress", query={})

    def is_graduated(self, mint):
        """Whether a coin has left its bonding curve, and which pool it trades in now when the pad says.

        Docs: https://memecoinapi.com/endpoints/is-graduated/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/curve/graduated", query={})

    def token(self, mint, *, chain=None):
        """Everything about one coin in one call: price, market cap, holders, launchpad, stage, links.

        Docs: https://memecoinapi.com/endpoints/token/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}", query={"chain": chain})

    def price(self, mint, *, chain=None):
        """The coin's price in USD and SOL right now, with its 24-hour change.

        Docs: https://memecoinapi.com/endpoints/price/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/price", query={"chain": chain})

    def ath(self, mint, *, chain=None):
        """The highest price and market cap the coin ever traded at, and how far below it is now.

        Docs: https://memecoinapi.com/endpoints/ath/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/ath", query={"chain": chain})

    def candles(self, mint, *, interval=None, limit=None, chain=None):
        """Open, high, low, close and volume candles for the coin's main pool.

        Docs: https://memecoinapi.com/endpoints/candles/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/candles", query={"interval": interval, "limit": limit, "chain": chain})

    def metadata(self, mint, *, chain=None):
        """The coin's name, ticker, description, image and the links its creator wrote about it.

        Docs: https://memecoinapi.com/endpoints/metadata/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/metadata", query={"chain": chain})

    def socials(self, mint, *, chain=None):
        """The coin's website, X and Telegram links, from its metadata and its listings.

        Docs: https://memecoinapi.com/endpoints/socials/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/socials", query={"chain": chain})

    def age(self, mint, *, chain=None):
        """When the coin was created and when it graduated, with its age in minutes.

        Docs: https://memecoinapi.com/endpoints/age/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/age", query={"chain": chain})

    def supply(self, mint, *, chain=None):
        """Total supply, decimals, and how much is still unsold on the pump.fun curve.

        Docs: https://memecoinapi.com/endpoints/supply/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/supply", query={"chain": chain})

    def holder_count(self, mint, *, chain=None):
        """How many wallets hold the coin, and how much the top 10, 20 and 40 hold together.

        Docs: https://memecoinapi.com/endpoints/holder-count/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/holder-count", query={"chain": chain})

    def pools(self, mint, *, chain=None):
        """Every pool the coin trades in, deepest first: DEX, liquidity, 24-hour volume.

        Docs: https://memecoinapi.com/endpoints/pools/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/pools", query={"chain": chain})

    def liquidity(self, mint, *, chain=None):
        """How many dollars sit in the coin's pools, in total and in its deepest one.

        Docs: https://memecoinapi.com/endpoints/liquidity/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/liquidity", query={"chain": chain})

    def volume(self, mint, *, chain=None):
        """Buy and sell volume, buy and sell counts, and the buy ratio over 5m, 1h, 6h and 24h.

        Docs: https://memecoinapi.com/endpoints/volume/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/volume", query={"chain": chain})

    def traders(self, mint, *, chain=None):
        """How many wallets traded the coin, net buyers, and buyers Jupiter rates as real (organic).

        Docs: https://memecoinapi.com/endpoints/traders/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/traders", query={"chain": chain})

    def trades(self, mint, *, min_usd=None, limit=None, chain=None):
        """The coin's latest trades in its main pool: wallet, buy or sell, size in USD, time.

        Docs: https://memecoinapi.com/endpoints/trades/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/trades", query={"min_usd": min_usd, "limit": limit, "chain": chain})

    def dex_paid(self, mint, *, chain=None):
        """Whether the team paid DexScreener for a profile, ads or boosts, and when.

        Docs: https://memecoinapi.com/endpoints/dex-paid/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/dex-paid", query={"chain": chain})

    def theme(self, mint, *, chain=None):
        """What the coin is about (dogs, AI, politics…), from the words in its name and description.

        Docs: https://memecoinapi.com/endpoints/theme/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/theme", query={"chain": chain})

    def copycats(self, mint, *, chain=None):
        """Other coins using the same ticker or name, oldest first, so you can tell the original.

        Docs: https://memecoinapi.com/endpoints/copycats/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/copycats", query={"chain": chain})

    def tokens(self, *, mints=None):
        """Up to 50 coins in one call: price, market cap, liquidity, volume, holders and launchpad for each.

        Docs: https://memecoinapi.com/endpoints/tokens/
        """
        return self._c.request("POST", "/v1/memecoin/tokens", query={}, body={"mints": mints})

    def prices(self, *, mints=None):
        """The price of up to 50 coins in one call, in USD and SOL, with each one's 24-hour change.

        Docs: https://memecoinapi.com/endpoints/prices/
        """
        return self._c.request("POST", "/v1/memecoin/prices", query={}, body={"mints": mints})

    def trending(self, *, window=None, limit=None, chain=None):
        """The memecoins trending right now: Jupiter's ranking on Solana, GeckoTerminal's on every other chain.

        Docs: https://memecoinapi.com/endpoints/trending/
        """
        return self._c.request("GET", "/v1/memecoin/trending", query={"window": window, "limit": limit, "chain": chain})

    def top_volume(self, *, window=None, limit=None, chain=None):
        """The memecoins with the most dollars traded in the window.

        Docs: https://memecoinapi.com/endpoints/top-volume/
        """
        return self._c.request("GET", "/v1/memecoin/top-volume", query={"window": window, "limit": limit, "chain": chain})

    def organic(self, *, window=None, limit=None, chain=None):
        """Memecoins with the most real (not bot) trading, by Jupiter's organic score.

        Docs: https://memecoinapi.com/endpoints/organic/
        """
        return self._c.request("GET", "/v1/memecoin/organic", query={"window": window, "limit": limit, "chain": chain})

    def gainers(self, *, window=None, limit=None, chain=None):
        """The memecoins up the most in the window, among those with real volume.

        Docs: https://memecoinapi.com/endpoints/gainers/
        """
        return self._c.request("GET", "/v1/memecoin/gainers", query={"window": window, "limit": limit, "chain": chain})

    def losers(self, *, window=None, limit=None, chain=None):
        """The memecoins down the most in the window, among those with real volume.

        Docs: https://memecoinapi.com/endpoints/losers/
        """
        return self._c.request("GET", "/v1/memecoin/losers", query={"window": window, "limit": limit, "chain": chain})

    def boosted(self, *, limit=None, chain=None):
        """Coins whose teams paid DexScreener for boosts (promotion), biggest spend first.

        Docs: https://memecoinapi.com/endpoints/boosted/
        """
        return self._c.request("GET", "/v1/memecoin/boosted", query={"limit": limit, "chain": chain})

    def profiles(self, *, limit=None, chain=None):
        """Coins that just paid for a DexScreener profile (a sign the team is still active).

        Docs: https://memecoinapi.com/endpoints/profiles/
        """
        return self._c.request("GET", "/v1/memecoin/profiles", query={"limit": limit, "chain": chain})

    def takeovers(self, *, limit=None, chain=None):
        """Coins whose creator left and the community took over (a CTO), newest first.

        Docs: https://memecoinapi.com/endpoints/takeovers/
        """
        return self._c.request("GET", "/v1/memecoin/takeovers", query={"limit": limit, "chain": chain})

    def search(self, *, q=None, limit=None, chain=None):
        """Find memecoins by name or ticker, most liquid first.

        Docs: https://memecoinapi.com/endpoints/search/
        """
        return self._c.request("GET", "/v1/memecoin/search", query={"q": q, "limit": limit, "chain": chain})

    def narratives(self, *, chain=None):
        """What people are launching coins about right now, from the names of the chain's newest coins.

        Docs: https://memecoinapi.com/endpoints/narratives/
        """
        return self._c.request("GET", "/v1/memecoin/narratives", query={"chain": chain})

    def chain_stats(self, *, chain=None):
        """A chain's 24h DEX volume and change, top DEXes and launchpads by volume and fees, and pump.fun launch rates.

        Docs: https://memecoinapi.com/endpoints/chain-stats/
        """
        return self._c.request("GET", "/v1/memecoin/chain-stats", query={"chain": chain})

    def chains_volume(self):
        """24h DEX volume and its change for the main memecoin chains, biggest first, with each chain's share.

        Docs: https://memecoinapi.com/endpoints/chains-volume/
        """
        return self._c.request("GET", "/v1/memecoin/chains-volume", query={})

    def audit(self, mint):
        """The fast checks in one call: mint and freeze authority, top-10 share, creator share and history.

        Docs: https://memecoinapi.com/endpoints/audit/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/audit", query={})

    def authorities(self, mint):
        """Who can print more of the coin or freeze holders, read from the mint itself, plus Token-2022 extras.

        Docs: https://memecoinapi.com/endpoints/authorities/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/authorities", query={})

    def warnings(self, mint):
        """The warnings Jupiter shows for this coin: unverified, brand new, low liquidity and the rest.

        Docs: https://memecoinapi.com/endpoints/warnings/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/warnings", query={})

    def sell_test(self, mint):
        """Whether you could sell right now: quotes a 0.1 SOL buy and selling it straight back.

        Docs: https://memecoinapi.com/endpoints/sell-test/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/sell-test", query={})

    def bubblemap(self, mint):
        """Top holders as bubbles, which wallets share a funder or funded each other, and how much each cluster holds.

        Docs: https://memecoinapi.com/endpoints/bubblemap/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/bubblemap", query={})

    def holders_top(self, mint):
        """The 20 largest holders with their % of supply, flagged when one is the curve, a pool or the dev.

        Docs: https://memecoinapi.com/endpoints/holders-top/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/holders/top", query={})

    def safety(self, mint, *, chain=None):
        """One 0-99 score for how likely you can sell this coin after buying it, with the plain facts behind it.

        Docs: https://memecoinapi.com/endpoints/safety/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/safety", query={"chain": chain})

    def holders(self, mint, *, chain=None):
        """Who holds this pump.fun coin: top wallets with their %, the creator, launch-block buyers, brand-new wallets.

        Docs: https://memecoinapi.com/endpoints/holders/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/holders", query={"chain": chain})

    def coin_creator(self, mint):
        """Who made this coin and how many coins they made and graduated before.

        Docs: https://memecoinapi.com/endpoints/coin-creator/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/creator", query={})

    def creator_coins(self, wallet, *, limit=None):
        """Every pump.fun coin a wallet created, newest first, with each one's stage and market cap.

        Docs: https://memecoinapi.com/endpoints/creator-coins/
        """
        return self._c.request("GET", f"/v1/memecoin/creator/{_seg(wallet)}/coins", query={"limit": limit})

    def creator_rewards(self, wallet):
        """The SOL in fees pump.fun owes this creator that they have not claimed yet.

        Docs: https://memecoinapi.com/endpoints/creator-rewards/
        """
        return self._c.request("GET", f"/v1/memecoin/creator/{_seg(wallet)}/rewards", query={})

    def creator_trades(self, mint):
        """Every buy and sell the coin's creator made of it: did the dev sell?

        Docs: https://memecoinapi.com/endpoints/creator-trades/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/creator-trades", query={})

    def creator(self, wallet, *, chain=None):
        """Every pump.fun coin this wallet created: how many, how many graduated, how many went to zero.

        Docs: https://memecoinapi.com/endpoints/creator/
        """
        return self._c.request("GET", f"/v1/memecoin/creator/{_seg(wallet)}", query={"chain": chain})

    def wallet_holdings(self, wallet, *, all_=None, chain=None):
        """The memecoins a wallet holds right now, with what each is worth.

        Docs: https://memecoinapi.com/endpoints/wallet-holdings/
        """
        return self._c.request("GET", f"/v1/memecoin/wallet/{_seg(wallet)}/holdings", query={"all": all_, "chain": chain})

    def wallet_trades(self, wallet, *, limit=None, chain=None):
        """A wallet's latest memecoin buys and sells, from its own transactions.

        Docs: https://memecoinapi.com/endpoints/wallet-trades/
        """
        return self._c.request("GET", f"/v1/memecoin/wallet/{_seg(wallet)}/trades", query={"limit": limit, "chain": chain})

    def wallet_pnl(self, wallet, *, mint=None, chain=None):
        """What a wallet spent and got back on one coin: realised profit, open position, in SOL and USD.

        Docs: https://memecoinapi.com/endpoints/wallet-pnl/
        """
        return self._c.request("GET", f"/v1/memecoin/wallet/{_seg(wallet)}/pnl", query={"mint": mint, "chain": chain})

    def wallet_age(self, wallet, *, chain=None):
        """When a wallet first appeared on chain, and whether it is brand new (under a day old).

        Docs: https://memecoinapi.com/endpoints/wallet-age/
        """
        return self._c.request("GET", f"/v1/memecoin/wallet/{_seg(wallet)}/age", query={"chain": chain})

    def pads(self, *, chain=None):
        """Every launchpad we recognise, its program, and whether its curve is decoded from chain or only detected.

        Docs: https://memecoinapi.com/endpoints/pads/
        """
        return self._c.request("GET", "/v1/memecoin/pads", query={"chain": chain})

    def launchpad(self, mint):
        """Which launchpad a coin was launched on, how we know, its curve account and its creator.

        Docs: https://memecoinapi.com/endpoints/launchpad/
        """
        return self._c.request("GET", f"/v1/memecoin/token/{_seg(mint)}/launchpad", query={})

    def pad_launches(self, pad, *, limit=None, chain=None):
        """The newest coins seen on one launchpad, newest first, with creator, market cap and curve %.

        Docs: https://memecoinapi.com/endpoints/pad-launches/
        """
        return self._c.request("GET", f"/v1/memecoin/pads/{_seg(pad)}/launches", query={"limit": limit, "chain": chain})

    def pad_stats(self, pad):
        """One launchpad's recent launches counted: how many, its share of all pads, how many graduated.

        Docs: https://memecoinapi.com/endpoints/pad-stats/
        """
        return self._c.request("GET", f"/v1/memecoin/pads/{_seg(pad)}/stats", query={})


class _Crypto:
    def __init__(self, c):
        self._c = c

    def price(self, *, mint=None, chain=None):
        """The USD price of up to 50 tokens at once. Pass addresses, or the chain's own coin by name (SOL, ETH…).

        Docs: https://memecoinapi.com/endpoints/price/
        """
        return self._c.request("GET", "/v1/crypto/price", query={"mint": mint, "chain": chain})

    def candles(self, mint, *, interval=None, limit=None, chain=None):
        """Open, high, low, close and volume candles for a token's busiest pair, newest first.

        Docs: https://memecoinapi.com/endpoints/candles/
        """
        return self._c.request("GET", f"/v1/crypto/token/{_seg(mint)}/candles", query={"interval": interval, "limit": limit, "chain": chain})

    def token(self, mint, *, chain=None):
        """Everything about one token: price, market cap, liquidity, volume, supply, who can mint, pairs, logo.

        Docs: https://memecoinapi.com/endpoints/token/
        """
        return self._c.request("GET", f"/v1/crypto/token/{_seg(mint)}", query={"chain": chain})

    def holders(self, mint, *, chain=None):
        """How many wallets hold a token, and what share of the supply the ten biggest hold.

        Docs: https://memecoinapi.com/endpoints/holders/
        """
        return self._c.request("GET", f"/v1/crypto/token/{_seg(mint)}/holders", query={"chain": chain})

    def pairs(self, mint, *, chain=None):
        """Every trading pair for a token, most liquid first, with price, liquidity and 24h volume.

        Docs: https://memecoinapi.com/endpoints/pairs/
        """
        return self._c.request("GET", f"/v1/crypto/token/{_seg(mint)}/pairs", query={"chain": chain})

    def wallet(self, wallet, *, chain=None):
        """What a wallet holds: the native coin and every token, with USD values and a total. chain=all for every chain.

        Docs: https://memecoinapi.com/endpoints/wallet/
        """
        return self._c.request("GET", f"/v1/crypto/wallet/{_seg(wallet)}", query={"chain": chain})

    def transactions(self, wallet, *, chain=None, limit=None):
        """A wallet's recent transactions, newest first: status, fee, every balance that moved, a one-line summary.

        Docs: https://memecoinapi.com/endpoints/transactions/
        """
        return self._c.request("GET", f"/v1/crypto/wallet/{_seg(wallet)}/transactions", query={"chain": chain, "limit": limit})

    def activity(self, wallet, *, chain=None, limit=None):
        """A wallet's recent activity in plain English, newest first: "Bought 1.2M BONK for 1.5 SOL on Raydium".

        Docs: https://memecoinapi.com/endpoints/activity/
        """
        return self._c.request("GET", f"/v1/crypto/wallet/{_seg(wallet)}/activity", query={"chain": chain, "limit": limit})

    def pnl(self, wallet, *, chain=None, days=None):
        """Realized and unrealized profit per token from the wallet's own trades over the last N days.

        Docs: https://memecoinapi.com/endpoints/pnl/
        """
        return self._c.request("GET", f"/v1/crypto/wallet/{_seg(wallet)}/pnl", query={"chain": chain, "days": days})

    def labels(self, wallet, *, chain=None):
        """What is known about an address: exchange or protocol names, contract or not, age, transaction count.

        Docs: https://memecoinapi.com/endpoints/labels/
        """
        return self._c.request("GET", f"/v1/crypto/wallet/{_seg(wallet)}/labels", query={"chain": chain})

    def transaction(self, signature, *, chain=None):
        """One transaction: status, fee, programs, every balance that moved, and what it did in one line.

        Docs: https://memecoinapi.com/endpoints/transaction/
        """
        return self._c.request("GET", f"/v1/crypto/transaction/{_seg(signature)}", query={"chain": chain})

    def block(self, *, chain=None):
        """The newest confirmed block: number, hash, time and how many transactions it holds.

        Docs: https://memecoinapi.com/endpoints/block/
        """
        return self._c.request("GET", "/v1/crypto/block/latest", query={"chain": chain})

    def rpc(self, *, method=None, params=None, chain=None):
        """Any read-only JSON-RPC method, answered by a healthy node. Nothing that signs or sends.

        Docs: https://memecoinapi.com/endpoints/rpc/
        """
        return self._c.request("POST", "/v1/crypto/rpc", query={}, body={"method": method, "params": params, "chain": chain})

    def status(self):
        """Whether each data source is answering right now: latency and last error from our own recent calls. No key.

        Docs: https://memecoinapi.com/endpoints/status/
        """
        return self._c.request("GET", "/v1/crypto/status", query={}, auth=False)

    def trending(self, *, window=None, chain=None):
        """The 20 tokens trending over the window, as full token records without the pair list.

        Docs: https://memecoinapi.com/endpoints/trending/
        """
        return self._c.request("GET", "/v1/crypto/trending", query={"window": window, "chain": chain})

    def feed(self, *, chain=None):
        """The 10 tokens trending over 24h on a chain, as full token records. No key, no charge, never an error.

        Docs: https://memecoinapi.com/endpoints/feed/
        """
        return self._c.request("GET", "/v1/crypto/feed", query={"chain": chain}, auth=False)

    def new(self, *, chain=None):
        """The newest tokens to get a trading pool, as full token records without the pair list.

        Docs: https://memecoinapi.com/endpoints/new/
        """
        return self._c.request("GET", "/v1/crypto/new", query={"chain": chain})

    def search(self, *, q=None, chain=None):
        """Find up to 10 tokens by name, symbol or address: exact matches first, then by 24h volume. No pair list.

        Docs: https://memecoinapi.com/endpoints/search/
        """
        return self._c.request("GET", "/v1/crypto/search", query={"q": q, "chain": chain})

    def perps(self, *, venue=None):
        """Every perpetual futures market on an exchange: mark price, funding, open interest, 24h volume. Biggest first.

        Docs: https://memecoinapi.com/endpoints/perps/
        """
        return self._c.request("GET", "/v1/crypto/perps", query={"venue": venue})

    def perp(self, symbol, *, venue=None):
        """One perpetual market: mark and index price, funding per 8h and per year, open interest and its 24h change.

        Docs: https://memecoinapi.com/endpoints/perp/
        """
        return self._c.request("GET", f"/v1/crypto/perp/{_seg(symbol)}", query={"venue": venue})

    def funding(self, symbol, *, venue=None, limit=None):
        """A perpetual's funding rate history, newest first, each payment also shown as a yearly percentage.

        Docs: https://memecoinapi.com/endpoints/funding/
        """
        return self._c.request("GET", f"/v1/crypto/perp/{_seg(symbol)}/funding", query={"venue": venue, "limit": limit})

    def perp_candles(self, symbol, *, venue=None, interval=None, limit=None):
        """Open, high, low, close and USD volume candles for a perpetual futures market, newest first.

        Docs: https://memecoinapi.com/endpoints/perp-candles/
        """
        return self._c.request("GET", f"/v1/crypto/perp/{_seg(symbol)}/candles", query={"venue": venue, "interval": interval, "limit": limit})


class MemecoinAPI:
    """api = MemecoinAPI()  # reads MEMECOINAPI_KEY
    api.memecoin.first_buyers(mint, limit=20)
    """

    def __init__(self, key=None, base_url=None, timeout=30, retries=0, retry_delay=0.5):
        self._c = _Client(
            key or os.environ.get("MEMECOINAPI_KEY"),
            base_url or os.environ.get("MEMECOINAPI_URL", "https://api.memecoinapi.com"),
            timeout,
            retries=retries,
            retry_delay=retry_delay,
        )
        self.memecoin = _Memecoin(self._c)
        self.crypto = _Crypto(self._c)
