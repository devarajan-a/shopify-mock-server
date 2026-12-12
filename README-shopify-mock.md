# Shopify Orders Python Mock

A dependency-free local mock for Shopify's REST Admin Get all orders endpoint.

## Run it

Requires Python 3.10 or newer.

~~~powershell
cd "<folder containing these files>"
python .\shopify_mock.py
~~~

The server listens on http://127.0.0.1:8000. It uses the development-only token dev-shopify-token by default.

## Request all orders

~~~powershell
curl.exe -H "X-Shopify-Access-Token: dev-shopify-token" "http://127.0.0.1:8000/admin/api/2026-10/orders.json?status=any"
~~~

You can also use the short alias GET /orders?status=any.

The mock supports status=open|closed|cancelled|any, financial_status=<value>, and limit (up to 250). Shopify's orders endpoint defaults to open orders, so include status=any when you want all statuses.

## Customize response data

Edit orders.json; the mock reloads that file on each request. It returns the file's orders inside Shopify's {"orders": [...]} response shape. The sample records are fictional.

## Configure the access token

Set a development token before starting the server:

~~~powershell
$env:MOCK_SHOPIFY_ACCESS_TOKEN = "your-local-test-token"
python .\shopify_mock.py
~~~

Then send the same value in the X-Shopify-Access-Token header. Do not use a production Shopify token for local mock calls. The mock checks that the header matches your configured development token; it does not contact Shopify.

For a backend running in a different container or machine, set MOCK_SHOPIFY_HOST to an address reachable from that backend. Keep the mock on a trusted development network.

## Shopify endpoint

GET /admin/api/2026-10/orders.json?status=any

The route accepts the configured API version (2026-10). The response includes the X-Shopify-API-Version: 2026-10 header.