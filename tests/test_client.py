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


if __name__ == "__main__":
    unittest.main()
