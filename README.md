# GeoVerio for Python

A synchronous client for Python 3.10 and later. No third-party runtime dependencies.

```sh
python -m pip install "geoverio @ git+https://github.com/GeoVerio/geoverio-python.git@v0.1.1"
```

Set GEOVERIO_API_KEY in your server environment. Run only the examples you need.

```python
from geoverio import GeoVerio, GeoVerioError

client = GeoVerio(timeout=8)
try:
    report = client.ip.lookup("8.8.8.8")
    print(report.get("network", {}).get("asn"))
except GeoVerioError as exc:
    print("Lookup failed", exc.status)
```

You can also pass a key from your secret manager with `GeoVerio(api_key=key)`.

```python
client.ip.self()
client.ip.batch(["8.8.8.8", "1.1.1.1"])
client.address.autocomplete("100 Main St", state="CA", limit=3)
client.tax.lookup("100 Main St, Chico, CA 95928")
client.payroll.quick(2000, "TX", frequency="biweekly")
```

The self endpoint sees the server's outbound address. A batch accepts up to 100 IPs. Inspect individual errors. Each answered IP can consume quota. HTTP errors expose a status code. Transport and decoding failures have no status. Requests are never retried automatically.

Run `python -m unittest discover -s tests` in a source checkout to test without a key.

## Usage

[Create a project](https://www.geoverio.com/register?utm_source=github&utm_medium=referral&utm_campaign=geoverio-python) and keep the key on the server. Requests use the project's allowance. Confirm a suggested address before using it. Treat location, tax and paycheck results as estimates. Avoid logging addresses, pay details and credentials.

[API reference](https://www.geoverio.com/docs) · [Guides](https://www.geoverio.com/guides/) · [Plans](https://www.geoverio.com/pricing)

## License

[MIT](LICENSE)
