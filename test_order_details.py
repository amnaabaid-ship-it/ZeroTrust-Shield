import sqlite3
import tempfile
import getpass
import csv

from pathlib import Path
from contextlib import closing
from unittest.mock import patch

import secure_access as auth
import project_store as store

from order_details import get_customer_order_items

admin_password = getpass.getpass("Admin password: ")
customer_password = getpass.getpass("Customer1 password: ")

records = []


def check(name, condition):

    status = "PASS" if condition else "FAIL"

    records.append({
        "test": name,
        "result": status
    })

    print(status, "|", name)


def denied(token, order_id):

    try:

        get_customer_order_items(token, order_id)
        return False

    except PermissionError:

        return True


def total(token, order_id):

    return sum(
        item["subtotal"]
        for item in get_customer_order_items(
            token, order_id
        )
    )


with tempfile.TemporaryDirectory() as folder:

    db = Path(folder) / "order_security_test.sqlite3"

    with closing(store.connect()) as source:

        with closing(sqlite3.connect(db)) as target:

            source.backup(target)

            columns = {
                row[1]
                for row in target.execute(
                    "PRAGMA table_info(access_users)"
                )
            }

            fields = sorted(columns & {
                "password_hash",
                "password_salt",
                "salt",
                "hashed_password"
            })

            if not (
                {"password_hash", "hashed_password"}
                & set(fields)
            ):
                raise SystemExit(
                    "Credential structure mismatch."
                )

            assignments = ", ".join(
                f"{field} = (SELECT {field} FROM access_users "
                "WHERE username = 'customer1')"
                for field in fields
            )

            with target:

                target.execute(
                    "UPDATE access_users SET "
                    + assignments
                    + ", failed_attempts = 0, locked_until = 0 "
                    "WHERE username = 'customer2'"
                )


    def test_connection():

        conn = sqlite3.connect(db)

        conn.row_factory = sqlite3.Row

        conn.execute("PRAGMA foreign_keys = ON")

        return conn


    with patch.object(
        store,
        "connect",
        side_effect=test_connection
    ):

        admin = auth.login(
            "admin", admin_password
        )

        c1 = auth.login(
            "customer1", customer_password
        )

        c2 = auth.login(
            "customer2", customer_password
        )

        if not all([admin, c1, c2]):
            raise SystemExit("Authentication failed.")

        check(
            "Customer1 own order totals correct",
            all(
                total(c1, oid) == amount
                for oid, amount in [
                    ("1234", 85000),
                    ("12345", 7000),
                    ("12346", 5000)
                ]
            )
        )

        check(
            "Customer2 own order totals correct",
            all(
                total(c2, oid) == amount
                for oid, amount in [
                    ("12347", 45000),
                    ("12348", 28000),
                    ("12349", 3600)
                ]
            )
        )

        check(
            "Customer1 cannot access Customer2 items",
            all(
                denied(c1, oid)
                for oid in ["12347", "12348", "12349"]
            )
        )

        check(
            "Customer2 cannot access Customer1 items",
            all(
                denied(c2, oid)
                for oid in ["1234", "12345", "12346"]
            )
        )

        check(
            "Unknown order access denied",
            denied(c1, "NONEXISTENT")
        )

        check(
            "Unauthenticated access denied",
            denied(None, "1234")
        )

        check(
            "Incorrect role access denied",
            denied(admin, "1234")
        )

        items = get_customer_order_items(c1, "1234")

        check(
            "Only permitted order fields returned",
            bool(items) and all(
                set(item) == {
                    "product_name",
                    "quantity",
                    "unit_price",
                    "subtotal"
                }
                for item in items
            )
        )

        previous_total = total(c1, "1234")

        with closing(test_connection()) as conn, conn:

            conn.execute("""
                UPDATE products
                SET price = price + 1000
                WHERE LOWER(name) = 'laptop'
            """)

        check(
            "Stored purchase price remains unchanged",
            total(c1, "1234") == previous_total
        )

        auth.logout(c1)

        check(
            "Revoked session access denied",
            denied(c1, "1234")
        )

        auth.logout(c2)
        auth.logout(admin)


output = Path("evaluation/final_regression")
output.mkdir(parents=True, exist_ok=True)

with (output / "order_details_security.csv").open(
    "w", newline="", encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=["test", "result"]
    )

    writer.writeheader()
    writer.writerows(records)


passed = sum(
    row["result"] == "PASS"
    for row in records
)

print("\n" + "=" * 60)
print("ORDER DETAILS SECURITY TESTING")
print("=" * 60)

print("TOTAL TESTS:", len(records))
print("PASSED:", passed)
print("FAILED:", len(records) - passed)

print("Original database preserved.")
print("Testing evidence saved successfully.")

