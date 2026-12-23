"""Synchronous server-side client for GeoVerio."""
import json
import math
import os
from ipaddress import ip_address
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler
from http.client import HTTPException

__all__ = ["GeoVerio", "GeoVerioError"]


class GeoVerioError(Exception):
    """Request failure. The status is None for a transport or decoding error."""

    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def _ip(value):
    if not isinstance(value, str) or "%" in value:
        raise ValueError("Expected an IPv4 or IPv6 literal")
    return str(ip_address(value))


def _text(value, minimum, maximum):
    if not isinstance(value, str) or not minimum <= len(value.strip()) <= maximum:
        raise ValueError("Invalid input length")
    return value.strip()


class _Resource:
    def __init__(self, send):
        self._send = send


class _IP(_Resource):
    def lookup(self, address: str, *, fields=None) -> dict:
        return self._send("ip", "ip/" + quote(_ip(address), safe=""), fields=fields)

    def self(self, *, fields=None) -> dict:
        """Look up the outbound address of this server."""
        return self._send("ip", "ip/self", fields=fields)

    def batch(self, ips, *, fields=None) -> dict:
        if not isinstance(ips, (list, tuple)) or not 1 <= len(ips) <= 100:
            raise ValueError("Provide 1 to 100 addresses")
        body = {"ips": [_ip(ip) for ip in ips]}
        if fields is not None:
            body["fields"] = fields
        return self._send("ip", "ip/batch", body=body)


class _Address(_Resource):
    def autocomplete(self, query: str, *, state=None, limit=None) -> dict:
        if limit is not None and (type(limit) is not int or not 1 <= limit <= 20):
            raise ValueError("limit must be between 1 and 20")
        return self._send("autocomplete", "autocomplete", q=_text(query, 2, 200),
                          state=state, limit=limit)


class _Tax(_Resource):
    def lookup(self, address: str) -> dict:
        return self._send("tax", "tax", address=_text(address, 3, 300))


class _Payroll(_Resource):
    def quick(self, gross, state: str, *, frequency="biweekly", filing_status=None,
              state_allowances=None, pay_date=None) -> dict:
        if isinstance(gross, bool) or not math.isfinite(gross) or gross <= 0:
            raise ValueError("gross must be positive")
        return self._send("payroll", "paycheck/quick", gross=gross,
                          state=_text(state, 2, 2).upper(), frequency=frequency,
                          filing_status=filing_status, state_allowances=state_allowances,
                          pay_date=pay_date)


class GeoVerio:
    """Read GEOVERIO_API_KEY by default. Timeout is in seconds."""

    def __init__(self, api_key=None, *, timeout=8):
        key = os.getenv("GEOVERIO_API_KEY") if api_key is None else api_key
        if not key or not all(33 <= ord(ch) <= 126 for ch in key.strip()) or not key.strip():
            raise ValueError("Set GEOVERIO_API_KEY")
        if not 0 < timeout <= 120:
            raise ValueError("Invalid timeout")
        self._key = key.strip()
        self._timeout = timeout
        self._opener = build_opener(_NoRedirect())
        self.ip = _IP(self._send)
        self.address = _Address(self._send)
        self.tax = _Tax(self._send)
        self.payroll = _Payroll(self._send)

    def _send(self, host, path, *, body=None, **params):
        query = urlencode({k: v for k, v in params.items() if v is not None})
        url = f"https://{host}.geoverio.com/v1/{path}" + ("?" + query if query else "")
        req = Request(url, headers={"Accept": "application/json"})
        req.add_unredirected_header("Authorization", "Bearer " + self._key)
        if body is not None:
            req.data = json.dumps(body).encode()
            req.add_header("Content-Type", "application/json")
        try:
            with self._opener.open(req, timeout=self._timeout) as result:
                report = json.load(result)
                if not isinstance(report, dict):
                    raise GeoVerioError("Invalid response")
                return report
        except HTTPError as exc:
            exc.close()
            raise GeoVerioError(f"GeoVerio HTTP {exc.code}", exc.code) from None
        except (URLError, OSError, HTTPException, ValueError):
            raise GeoVerioError("Transport failure or invalid response") from None
