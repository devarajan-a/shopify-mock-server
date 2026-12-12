#!/usr/bin/env python3
"""Small local Shopify Orders API mock; uses only the Python standard library."""

from __future__ import annotations

import hmac
import json
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parent
ORDERS_FILE = ROOT / "orders.json"
API_VERSION = "2026-10"
ACCESS_TOKEN = os.environ.get("MOCK_SHOPIFY_ACCESS_TOKEN", "dev-shopify-token")
HOST = os.environ.get("MOCK_SHOPIFY_HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", os.environ.get("MOCK_SHOPIFY_PORT", "8000")))
ORDERS_PATH = re.compile(r"^/admin/api/" + re.escape(API_VERSION) + r"/orders\.json$")


class ShopifyMockHandler(BaseHTTPRequestHandler):
    server_version = "ShopifyOrdersMock/1.0"

    def _send_json(self, status: int, payload: object) -> None:
        body = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Shopify-API-Version", API_VERSION)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed = urlsplit(self.path)
        if parsed.path == "/health":
            self._send_json(200, {"ok": True, "service": "shopify-orders-mock"})
            return

        if parsed.path != "/orders" and not ORDERS_PATH.fullmatch(parsed.path):
            self._send_json(404, {"errors": "Not found"})
            return

        supplied_token = self.headers.get("X-Shopify-Access-Token", "")
        if not hmac.compare_digest(supplied_token, ACCESS_TOKEN):
            self._send_json(401, {"errors": "Invalid Shopify access token"})
            return

        try:
            with ORDERS_FILE.open("r", encoding="utf-8") as orders_file:
                loaded_data = json.load(orders_file)

            # Accept either a bare JSON array or Shopify's {"orders": [...]} shape.
            if isinstance(loaded_data, list):
                orders = loaded_data
            elif isinstance(loaded_data, dict):
                orders = loaded_data.get("orders")
            else:
                orders = None

            if not isinstance(orders, list):
                raise ValueError(
                    'orders.json must be a JSON array or an object with an "orders" array'
                )
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            self._send_json(500, {"errors": f"Could not load orders.json: {exc}"})
            return

        params = parse_qs(parsed.query)
        status_filter = params.get("status", ["open"])[0].lower()
        if status_filter not in {"open", "closed", "cancelled", "any"}:
            self._send_json(400, {"errors": "status must be open, closed, cancelled, or any"})
            return

        if status_filter != "any":
            def order_status(order: dict) -> str:
                if order.get("cancelled_at"):
                    return "cancelled"
                if order.get("closed_at"):
                    return "closed"
                return "open"

            orders = [order for order in orders if order_status(order) == status_filter]

        financial_status = params.get("financial_status", ["any"])[0].lower()
        if financial_status != "any":
            orders = [
                order for order in orders
                if str(order.get("financial_status", "")).lower() == financial_status
            ]

        try:
            limit = min(max(int(params.get("limit", ["50"])[0]), 1), 250)
        except ValueError:
            self._send_json(400, {"errors": "limit must be an integer"})
            return

        self._send_json(200, {"orders": orders[:limit]})

    def log_message(self, fmt: str, *args: object) -> None:
        # Keep request headers (including tokens) out of logs.
        print(f"{self.address_string()} - {fmt % args}")


if __name__ == "__main__":
    print(f"Shopify Orders mock listening at http://{HOST}:{PORT}")
    print(f"Shopify API version path: /admin/api/{API_VERSION}/orders.json?status=any")
    print("Use the dev token 'dev-shopify-token' unless MOCK_SHOPIFY_ACCESS_TOKEN is set.")
    ThreadingHTTPServer((HOST, PORT), ShopifyMockHandler).serve_forever()