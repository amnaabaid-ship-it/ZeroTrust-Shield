import json
import time
import hmac
import secrets

from pathlib import Path
from urllib.request import Request, urlopen
from concurrent.futures import ThreadPoolExecutor

from agent_services import PORTS, signature

BASE = Path(__file__).resolve().parent


def check_agent(agent):

    started = time.perf_counter()

    try:

        nonce = secrets.token_hex(16)

        packet = {
            "nonce": nonce,
            "timestamp": time.time()
        }

        body = json.dumps(packet).encode("utf-8")

        request = Request(
            f"http://127.0.0.1:{PORTS[agent]}/health",
            data=body,
            headers={
                "Content-Type": "application/json",
                "X-Agent-Signature": signature(agent, body)
            },
            method="POST"
        )

        with urlopen(request, timeout=5) as response:

            raw = response.read()

            supplied = response.headers.get(
                "X-Agent-Signature", ""
            )

        valid_signature = hmac.compare_digest(
            supplied,
            signature(agent, raw)
        )

        data = json.loads(raw)

        if not (
            valid_signature
            and data["agent"] == agent
            and data["nonce"] == nonce
            and data["status"] == "ONLINE"
            and data["port"] == PORTS[agent]
        ):
            raise ValueError("Health verification failed")

        status = "ONLINE"
        detail = "Authenticated health response verified"

    except Exception:

        status = "UNAVAILABLE"
        detail = "Health verification failed"

    return {
        "service": agent.title() + " Agent",
        "port": PORTS[agent],
        "status": status,
        "response_ms": round(
            (time.perf_counter() - started) * 1000, 2
        ),
        "detail": detail
    }


def check_ollama():

    started = time.perf_counter()

    try:

        with urlopen(
            "http://127.0.0.1:11434/api/tags",
            timeout=5
        ) as response:

            data = json.loads(response.read())

        models = [
            model.get("name")
            for model in data.get("models", [])
        ]

        if "qwen3:0.6b" in models:

            status = "ONLINE"
            detail = "Qwen3 model available"

        else:

            status = "DEGRADED"
            detail = "Required Qwen3 model missing"

    except Exception:

        status = "UNAVAILABLE"
        detail = "Ollama API unavailable"

    return {
        "service": "Ollama AI Engine",
        "port": 11434,
        "status": status,
        "response_ms": round(
            (time.perf_counter() - started) * 1000, 2
        ),
        "detail": detail
    }


def check_courier():

    started = time.perf_counter()

    try:

        token = (
            BASE / ".courier_token"
        ).read_text(encoding="utf-8-sig").strip()

        request = Request(
            "http://127.0.0.1:8765/api/orders/1234",
            headers={
                "Authorization": "Bearer " + token
            }
        )

        with urlopen(request, timeout=5) as response:

            data = json.loads(response.read())

        if (
            str(data.get("order_id")) != "1234"
            or data.get("verified") is not True
            or not data.get("status")
        ):
            raise ValueError("Invalid courier response")

        status = "ONLINE"
        detail = "Authenticated demo API response verified"

    except Exception:

        status = "UNAVAILABLE"
        detail = "Courier verification failed"

    return {
        "service": "Courier REST API",
        "port": 8765,
        "status": status,
        "response_ms": round(
            (time.perf_counter() - started) * 1000, 2
        ),
        "detail": detail
    }


def check_all_services():

    with ThreadPoolExecutor(max_workers=5) as executor:

        checks = [
            executor.submit(check_agent, "support"),
            executor.submit(check_agent, "inventory"),
            executor.submit(check_agent, "database"),
            executor.submit(check_courier),
            executor.submit(check_ollama)
        ]

        return [check.result() for check in checks]


if __name__ == "__main__":

    print("=" * 60)
    print("ZERO TRUST - LIVE SERVICE HEALTH MONITOR")
    print("=" * 60)

    results = check_all_services()

    for row in results:

        print(
            row["service"],
            "| Port:", row["port"],
            "|", row["status"],
            "|", row["response_ms"], "ms"
        )

        print("Verification:", row["detail"])

    print("\nTOTAL SERVICES:", len(results))

    print("ONLINE:", sum(
        row["status"] == "ONLINE"
        for row in results
    ))

    print("UNAVAILABLE:", sum(
        row["status"] == "UNAVAILABLE"
        for row in results
    ))

    print("DEGRADED:", sum(
        row["status"] == "DEGRADED"
        for row in results
    ))

