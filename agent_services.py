
import sys
import json
import time
import hmac
import hashlib
import secrets

from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.request import Request, urlopen

import secure_access as auth

from llm_agents import IntelligentSupportAgent
from llm_engine import LLMError

from agents import (
    InventoryAgent,
    DatabaseFinancialAgent
)

BASE = Path(__file__).resolve().parent

KEY_FILE = BASE / ".agent_service_keys.json"

PORTS = {
    "support": 8771,
    "inventory": 8772,
    "database": 8773
}


class AgentServiceError(LLMError):
    pass


def setup_keys():

    if not KEY_FILE.exists():

        keys = {
            name: secrets.token_hex(32)
            for name in PORTS
        }

        KEY_FILE.write_text(
            json.dumps(keys),
            encoding="utf-8"
        )

    print("Agent authentication keys ready.")


def signature(agent, body):

    keys = json.loads(
        KEY_FILE.read_text(encoding="utf-8")
    )

    return hmac.new(
        bytes.fromhex(keys[agent]),
        body,
        hashlib.sha256
    ).hexdigest()


# ========================================
# AGENT OPERATIONS
# ========================================

def execute_agent(agent, token, value):

    auth.require_role(token, "customer")

    if agent == "support":

        return IntelligentSupportAgent().analyze_request(
            value
        )

    if agent == "inventory":

        return InventoryAgent().lookup_product(
            value
        )

    if agent == "database":

        if not auth.authorize_order(token, value):

            raise PermissionError(
                "Order ownership verification failed"
            )

        return DatabaseFinancialAgent().lookup_demo_order(
            value
        )

    raise PermissionError("Unknown agent")


# ========================================
# AUTHENTICATED HTTP SERVER
# ========================================

def start_service(agent):

    seen = {}

    class Handler(BaseHTTPRequestHandler):

        def send_result(self, status, result):

            body = json.dumps(result).encode("utf-8")

            self.send_response(status)

            self.send_header(
                "Content-Type", "application/json"
            )

            self.send_header(
                "X-Agent-Signature",
                signature(agent, body)
            )

            self.send_header(
                "Content-Length", str(len(body))
            )

            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):

            if self.path not in ("/execute", "/health"):

                self.send_result(
                    404, {"error": "Invalid endpoint"}
                )

                return

            try:

                length = int(
                    self.headers.get("Content-Length", "0")
                )

                if not 0 < length <= 16000:
                    raise ValueError("Invalid request size")

                self.connection.settimeout(5)

                body = self.rfile.read(length)

                supplied = self.headers.get(
                    "X-Agent-Signature", ""
                )

                if not hmac.compare_digest(
                    supplied.encode("utf-8"),
                    signature(agent, body).encode("utf-8")
                ):

                    self.send_result(
                        401,
                        {"error": "Invalid signature"}
                    )

                    return

                packet = json.loads(body)

                now = time.time()

                timestamp = float(packet["timestamp"])

                if not now - 30 <= timestamp <= now + 30:

                    raise PermissionError(
                        "Expired request"
                    )

                for key in list(seen):

                    if seen[key] < now - 60:
                        del seen[key]

                nonce = packet["nonce"]

                if nonce in seen:

                    raise PermissionError(
                        "Replay detected"
                    )

                seen[nonce] = now

                if self.path == "/health":

                    self.send_result(200, {
                        "agent": agent,
                        "nonce": nonce,
                        "status": "ONLINE",
                        "port": PORTS[agent]
                    })

                    return

                value = packet["value"]

                if not isinstance(value, str):

                    raise ValueError("Invalid input")

                result = execute_agent(
                    agent,
                    packet["token"],
                    value
                )

                self.send_result(200, {
                    "agent": agent,
                    "nonce": nonce,
                    "result": result
                })

            except PermissionError:

                self.send_result(
                    403,
                    {"error": "Access denied"}
                )

            except Exception:

                self.send_result(
                    503,
                    {"error": "Agent operation failed safely"}
                )

    server = HTTPServer(
        ("127.0.0.1", PORTS[agent]),
        Handler
    )

    print("=" * 50)
    print("AGENT:", agent.upper())
    print("PORT:", PORTS[agent])
    print("Authentication: HMAC-SHA256")
    print("Replay Protection: ENABLED")
    print("STATUS: RUNNING", flush=True)
    print("=" * 50)

    server.serve_forever()


# ========================================
# AUTHENTICATED HTTP CLIENT
# ========================================

def call_agent(agent, token, value):

    nonce = secrets.token_hex(16)

    packet = {
        "token": token,
        "value": str(value),
        "timestamp": time.time(),
        "nonce": nonce
    }

    body = json.dumps(packet).encode("utf-8")

    try:

        request = Request(

            f"http://127.0.0.1:{PORTS[agent]}/execute",

            data=body,

            headers={
                "Content-Type": "application/json",
                "X-Agent-Signature": signature(agent, body)
            },

            method="POST"
        )

        with urlopen(request, timeout=130) as response:

            raw = response.read()

            supplied = response.headers.get(
                "X-Agent-Signature", ""
            )

        if not hmac.compare_digest(
            supplied.encode("utf-8"),
            signature(agent, raw).encode("utf-8")
        ):

            raise AgentServiceError(
                "Invalid agent response signature"
            )

        result = json.loads(raw)

        if (
            result["agent"] != agent
            or result["nonce"] != nonce
        ):

            raise AgentServiceError(
                "Agent response verification failed"
            )

        return result["result"]

    except Exception as error:

        raise AgentServiceError(
            f"{agent} service request failed"
        ) from error


if __name__ == "__main__":

    if len(sys.argv) != 2:

        print("Usage: python agent_services.py setup")
        print("Or specify support, inventory, database")

    elif sys.argv[1] == "setup":

        setup_keys()

    elif sys.argv[1] in PORTS:

        start_service(sys.argv[1])

    else:

        print("Invalid agent name")
