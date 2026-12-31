import json
import time
import secrets
import getpass

from urllib.request import Request, urlopen
from urllib.error import HTTPError

import secure_access as auth

from agent_services import (
    signature,
    PORTS,
    call_agent
)

password = getpass.getpass("Customer1 password: ")
token = auth.login("customer1", password)

if not token:
    raise SystemExit("Authentication failed")


def send(agent, body, signed):

    request = Request(
        f"http://127.0.0.1:{PORTS[agent]}/execute",
        data=body,
        headers={
            "Content-Type": "application/json",
            "X-Agent-Signature": signed
        },
        method="POST"
    )

    try:
        with urlopen(request, timeout=30) as response:
            return response.status

    except HTTPError as error:
        return error.code


def packet(value, timestamp=None):

    return json.dumps({
        "token": token,
        "value": value,
        "timestamp": time.time() if timestamp is None else timestamp,
        "nonce": secrets.token_hex(16)
    }).encode("utf-8")


results = []


def check(name, expected, actual):

    status = "PASS" if expected == actual else "FAIL"

    results.append({
        "test": name,
        "expected": expected,
        "actual": actual,
        "result": status
    })

    print(status, "|", name, "| HTTP", actual)


try:

    body = packet("laptop")
    signed = signature("inventory", body)

    check(
        "Authenticated request",
        200,
        send("inventory", body, signed)
    )

    check(
        "Replay attack",
        403,
        send("inventory", body, signed)
    )

    modified = packet("monitor")

    check(
        "Message tampering",
        401,
        send("inventory", modified, signed)
    )

    expired = packet("laptop", time.time() - 120)

    check(
        "Expired timestamp",
        403,
        send(
            "inventory",
            expired,
            signature("inventory", expired)
        )
    )

    unauthorized = packet("12347")

    check(
        "Unauthorized order ownership",
        403,
        send(
            "database",
            unauthorized,
            signature("database", unauthorized)
        )
    )

    own_order = packet("1234")

    check(
        "Authorized order retrieval",
        200,
        send(
            "database",
            own_order,
            signature("database", own_order)
        )
    )

    auth.logout(token)

    revoked = packet("laptop")

    check(
        "Revoked session",
        403,
        send(
            "inventory",
            revoked,
            signature("inventory", revoked)
        )
    )

finally:

    auth.logout(token)


import pandas as pd
from pathlib import Path

output = Path("evaluation/service_security")
output.mkdir(parents=True, exist_ok=True)

df = pd.DataFrame(results)

df.to_csv(
    output / "service_security_tests.csv",
    index=False
)

print("\nTOTAL TESTS:", len(df))
print("PASSED:", (df["result"] == "PASS").sum())
print("FAILED:", (df["result"] == "FAIL").sum())

print("Security evidence saved successfully.")
