
import json
import secrets
import hmac
import re

from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import Request, urlopen


BASE = Path(__file__).resolve().parent
TOKEN_FILE = BASE / ".courier_token"

HOST = "127.0.0.1"
PORT = 8765
API_URL = f"http://{HOST}:{PORT}"


# Synthetic courier records

ORDERS = {
    "1234": "shipped",
    "12345": "shipped",
    "12346": "processing",
    "12347": "delivered",
    "12348": "cancelled",
    "12349": "pending"
}


class CourierAPIError(Exception):
    pass


# ========================================
# SECURE TOKEN
# ========================================

def get_token():

    return TOKEN_FILE.read_text(
        encoding="utf-8"
    ).strip()


# ========================================
# REST API SERVER
# ========================================

class CourierHandler(BaseHTTPRequestHandler):

    def send_json(self, status, data):

        body = json.dumps(data).encode("utf-8")

        self.send_response(status)
        self.send_header(
            "Content-Type", "application/json"
        )
        self.send_header(
            "Content-Length", str(len(body))
        )
        self.send_header(
            "Cache-Control", "no-store"
        )
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):

        # Verify API identity

        supplied = self.headers.get(
            "Authorization", ""
        )

        expected = "Bearer " + get_token()

        if not hmac.compare_digest(
            supplied.encode("utf-8"),
            expected.encode("utf-8")
        ):

            self.send_json(401, {
                "error": "Unauthorized API request"
            })

            return

        # Validate endpoint and order ID

        match = re.fullmatch(
            r"/api/orders/([0-9]{1,10})",
            self.path
        )

        if not match:

            self.send_json(404, {
                "error": "Endpoint not found"
            })

            return

        order_id = match.group(1)

        if order_id not in ORDERS:

            self.send_json(404, {
                "error": "Order not found"
            })

            return

        self.send_json(200, {
            "order_id": order_id,
            "status": ORDERS[order_id],
            "provider": "Demo Courier Service",
            "verified": True
        })


# ========================================
# SECURE REST API CLIENT
# ========================================

def fetch_courier_status(order_id):

    order_id = str(order_id).strip()

    if not re.fullmatch(r"[0-9]{1,10}", order_id):
        raise CourierAPIError("Invalid order ID")

    try:

        request = Request(
            f"{API_URL}/api/orders/{order_id}",
            headers={
                "Authorization": "Bearer " + get_token(),
                "Accept": "application/json"
            },
            method="GET"
        )

        with urlopen(request, timeout=5) as response:

            data = json.loads(
                response.read().decode("utf-8")
            )

        if (
            data.get("verified") is not True
            or data.get("order_id") != order_id
            or data.get("status") not in {
                "shipped",
                "processing",
                "delivered",
                "cancelled",
                "pending"
            }
        ):

            raise CourierAPIError(
                "Invalid courier response"
            )

        return data

    except Exception as error:

        raise CourierAPIError(
            "Courier API verification failed"
        ) from error


# ========================================
# START SERVER
# ========================================

if __name__ == "__main__":

    if not TOKEN_FILE.exists():

        TOKEN_FILE.write_text(
            secrets.token_urlsafe(32),
            encoding="utf-8"
        )

    print("=" * 50)
    print("ZERO TRUST - SECURE COURIER API")
    print("=" * 50)
    print("Server:", API_URL)
    print("Authentication: Bearer Token Enabled")
    print("Method: GET")
    print("Status: RUNNING")
    print("=" * 50, flush=True)

    server = ThreadingHTTPServer(
        (HOST, PORT),
        CourierHandler
    )

    try:
        server.serve_forever()

    except KeyboardInterrupt:
        server.server_close()
