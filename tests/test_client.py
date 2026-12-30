import io
import json
import os
import unittest
import urllib.error
from unittest import mock

import memecoin_api
from memecoin_api import MemecoinAPI, MemecoinAPIError

MINT = "8o9YbJHdhhpJgyPoWDRZBqvJkKCiKZYuVkW6Qpccpump"


class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class Tests(unittest.TestCase):
    def setUp(self):
        self.api = MemecoinAPI(key="c2a_test")

    def test_error_repr(self):
        error = MemecoinAPIError("bad", 429, "rate_limited")
        self.assertEqual(repr(error), "MemecoinAPIError('bad', status=429, code='rate_limited')")
        self.assertEqual(str(error), "bad")

    def test_every_endpoint(self):
        n = len([m for m in dir(self.api.memecoin) if not m.startswith("_")]) + len([m for m in dir(self.api.crypto) if not m.startswith("_")])
        self.assertEqual(n, 88)

    def test_get(self):
        with mock.patch("urllib.request.urlopen", return_value=FakeResp(json.dumps({"data": {"ok": 1}}).encode())) as u:
            self.assertEqual(self.api.memecoin.first_buyers(MINT, limit=5), {"ok": 1})
            req = u.call_args[0][0]
            self.assertEqual(req.full_url, "https://api.memecoinapi.com/v1/memecoin/token/%s/first-buyers?limit=5" % MINT)
            self.assertEqual(req.get_header("Authorization"), "Bearer c2a_test")

    def test_post(self):
        with mock.patch("urllib.request.urlopen", return_value=FakeResp(b'{"data": {}}')) as u:
            self.api.memecoin.prices(mints=[MINT])
            req = u.call_args[0][0]
            self.assertEqual(req.get_method(), "POST")
            self.assertEqual(json.loads(req.data), {"mints": [MINT]})

    def test_non_json_http_error(self):
        error = urllib.error.HTTPError("https://example.com", 502, "Bad Gateway", {}, io.BytesIO(b"<html>Bad Gateway</html>"))
        with mock.patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(MemecoinAPIError) as c:
                self.api.memecoin.trending()
        self.assertEqual(str(c.exception), "HTTP 502")
        self.assertEqual(c.exception.status, 502)
        self.assertIsNone(c.exception.code)

    def test_missing_path_value(self):
        with mock.patch("urllib.request.urlopen") as u:
            for mint in ("", None):
                with self.subTest(mint=mint):
                    with self.assertRaises(MemecoinAPIError) as c:
                        self.api.memecoin.first_buyers(mint)
                    self.assertEqual(c.exception.status, 400)
                    self.assertEqual(c.exception.code, "missing_param")
            u.assert_not_called()

    def test_boolean_query_params(self):
        for value, expected in ((True, "all=true"), (False, "all=false")):
            with self.subTest(value=value):
                with mock.patch("urllib.request.urlopen", return_value=FakeResp(b'{"data": {}}')) as u:
                    self.api.memecoin.wallet_holdings("wallet", all_=value)
                    self.assertEqual(u.call_args[0][0].full_url.split("?")[-1], expected)

    def test_post_omits_none_values(self):
        with mock.patch("urllib.request.urlopen", return_value=FakeResp(b'{"data": {}}')) as u:
            self.api.crypto.rpc(method="getSlot", params=[], chain=None)
            self.assertEqual(json.loads(u.call_args[0][0].data), {"method": "getSlot", "params": []})

    def test_network_error_wrapped(self):
        with mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("Name or service not known")):
            with self.assertRaises(MemecoinAPIError) as c:
                self.api.memecoin.trending()
            self.assertIsNone(c.exception.status)
            self.assertEqual(c.exception.code, "network_error")

    def test_timeout_wrapped(self):
        with mock.patch("urllib.request.urlopen", side_effect=TimeoutError("timed out")):
            with self.assertRaises(MemecoinAPIError) as c:
                self.api.memecoin.trending()
            self.assertIsNone(c.exception.status)
            self.assertEqual(c.exception.code, "timeout")

    def test_missing_key(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(MemecoinAPIError) as c:
                MemecoinAPI().memecoin.trending()
            self.assertEqual(c.exception.code, "missing_api_key")

    def test_keyless_endpoints_without_key(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            api = MemecoinAPI(key=None)
            with mock.patch(
                "urllib.request.urlopen",
                side_effect=[
                    FakeResp(json.dumps({"data": {"status": "ok"}}).encode()),
                    FakeResp(json.dumps({"data": [{"symbol": "TEST"}]}).encode()),
                ],
            ) as u:
                self.assertEqual(api.crypto.status(), {"status": "ok"})
                self.assertEqual(api.crypto.feed(), [{"symbol": "TEST"}])
                self.assertEqual(u.call_count, 2)
                for call in u.call_args_list:
                    req = call[0][0]
                    self.assertIsNone(req.get_header("Authorization"))
            with self.assertRaises(MemecoinAPIError) as c:
                api.memecoin.launches()
            self.assertEqual(c.exception.code, "missing_api_key")


    def test_retry_429_then_200(self):
        api = MemecoinAPI(key="c2a_test", retries=1, retry_delay=0.25)
        err = urllib.error.HTTPError("https://example.com", 429, "Too Many Requests", {}, io.BytesIO(b'{"error":{"message":"slow down","code":"rate_limited"}}'))
        with mock.patch("urllib.request.urlopen", side_effect=[err, FakeResp(b'{"data": {"ok": true}}')]) as u, \
             mock.patch("memecoin_api.time.sleep") as sleep_mock:
            self.assertEqual(api.memecoin.trending(), {"ok": True})
            self.assertEqual(u.call_count, 2)
            sleep_mock.assert_called_once_with(0.25)

    def test_retry_honors_numeric_retry_after_header(self):
        api = MemecoinAPI(key="c2a_test", retries=1, retry_delay=0.5)
        err = urllib.error.HTTPError("https://example.com", 429, "Too Many Requests", {"Retry-After": "2.5"}, io.BytesIO(b'{"error":{"message":"slow down"}}'))
        with mock.patch("urllib.request.urlopen", side_effect=[err, FakeResp(b'{"data": [1]}')]) as u, \
             mock.patch("memecoin_api.time.sleep") as sleep_mock:
            self.assertEqual(api.memecoin.trending(), [1])
            self.assertEqual(u.call_count, 2)
            sleep_mock.assert_called_once_with(2.5)

    def test_retry_5xx_backoff_and_exhaustion(self):
        api = MemecoinAPI(key="c2a_test", retries=2, retry_delay=0.5)
        e1 = urllib.error.HTTPError("https://example.com", 503, "Service Unavailable", {"retry-after": "not-a-number"}, io.BytesIO(b""))
        e2 = urllib.error.HTTPError("https://example.com", 502, "Bad Gateway", {}, io.BytesIO(b""))
        e3 = urllib.error.HTTPError("https://example.com", 504, "Gateway Timeout", {}, io.BytesIO(b'{"error":{"message":"timed out","code":"upstream_timeout"}}'))
        with mock.patch("urllib.request.urlopen", side_effect=[e1, e2, e3]) as u, \
             mock.patch("memecoin_api.time.sleep") as sleep_mock:
            with self.assertRaises(MemecoinAPIError) as c:
                api.memecoin.trending()
            self.assertEqual(c.exception.status, 504)
            self.assertEqual(c.exception.code, "upstream_timeout")
            self.assertEqual(str(c.exception), "timed out")
            self.assertEqual(u.call_count, 3)
            self.assertEqual(sleep_mock.call_args_list, [mock.call(0.5), mock.call(1.0)])

    def test_retry_never_retries_401(self):
        api = MemecoinAPI(key="c2a_test", retries=2, retry_delay=0.5)
        err = urllib.error.HTTPError("https://example.com", 401, "Unauthorized", {"Retry-After": "1"}, io.BytesIO(b'{"error":{"message":"bad key","code":"unauthorized"}}'))
        with mock.patch("urllib.request.urlopen", side_effect=err) as u, \
             mock.patch("memecoin_api.time.sleep") as sleep_mock:
            with self.assertRaises(MemecoinAPIError) as c:
                api.memecoin.trending()
            self.assertEqual(c.exception.status, 401)
            self.assertEqual(u.call_count, 1)
            sleep_mock.assert_not_called()

    def test_retries_zero_makes_single_request(self):
        api = MemecoinAPI(key="c2a_test", retries=0, retry_delay=0.5)
        err = urllib.error.HTTPError("https://example.com", 429, "Too Many Requests", {"Retry-After": "1"}, io.BytesIO(b'{"error":{"message":"slow down"}}'))
        with mock.patch("urllib.request.urlopen", side_effect=err) as u, \
             mock.patch("memecoin_api.time.sleep") as sleep_mock:
            with self.assertRaises(MemecoinAPIError) as c:
                api.memecoin.trending()
            self.assertEqual(c.exception.status, 429)
            self.assertEqual(u.call_count, 1)
            sleep_mock.assert_not_called()

if __name__ == "__main__":
    unittest.main()
