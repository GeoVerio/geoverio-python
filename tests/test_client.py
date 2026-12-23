import io
import json
import unittest
from urllib.error import HTTPError
from unittest.mock import Mock
from geoverio import GeoVerio, GeoVerioError


class ClientTest(unittest.TestCase):
    def setUp(self):
        self.client = GeoVerio("fixture")
        self.send = self.client._opener.open = Mock(side_effect=lambda *a, **kw: io.BytesIO(b'{"ok":true}'))

    def check(self, value, url):
        self.assertEqual(value, {"ok": True})
        request = self.send.call_args.args[0]
        self.assertEqual(request.full_url, "https://" + url)
        self.assertEqual(request.get_header("Authorization"), "Bearer fixture")
        self.assertEqual(self.send.call_args.kwargs["timeout"], 8)
        return request

    def test_routes(self):
        c = self.client
        self.check(c.ip.lookup("::1", fields="network"), "ip.geoverio.com/v1/ip/%3A%3A1?fields=network")
        self.check(c.ip.self(), "ip.geoverio.com/v1/ip/self")
        req = self.check(c.ip.batch(["8.8.8.8"]), "ip.geoverio.com/v1/ip/batch")
        self.assertEqual(req.get_method(), "POST")
        self.assertEqual(json.loads(req.data), {"ips": ["8.8.8.8"]})
        self.check(c.address.autocomplete("A & B", limit=2), "autocomplete.geoverio.com/v1/autocomplete?q=A+%26+B&limit=2")
        self.check(c.tax.lookup("95928"), "tax.geoverio.com/v1/tax?address=95928")
        self.check(c.payroll.quick(20, "tx"), "payroll.geoverio.com/v1/paycheck/quick?gross=20&state=TX&frequency=biweekly")

    def test_reject_invalid(self):
        for op, val in [(self.client.ip.lookup, "example.com"), (self.client.ip.batch, ["::1"] * 101),
                        (self.client.tax.lookup, ""), (self.client.address.autocomplete, "x")]:
            with self.assertRaises(ValueError):
                op(val)
        self.send.assert_not_called()

    def test_errors(self):
        for status in [302, 401, 429]:
            self.send.side_effect = HTTPError("redact", status, "fixture", {}, io.BytesIO())
            with self.assertRaises(GeoVerioError) as caught:
                self.client.ip.self()
            self.assertEqual(caught.exception.status, status)
            self.assertNotIn("fixture", str(caught.exception))
        self.send.side_effect = TimeoutError("fixture")
        with self.assertRaises(GeoVerioError):
            self.client.ip.self()
