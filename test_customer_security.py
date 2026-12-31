import sqlite3
import tempfile
import getpass
import pandas as pd

from pathlib import Path
from contextlib import closing
from unittest.mock import patch

import secure_access as auth

from customer_catalog import get_customer_products
from customer_orders import get_customer_orders
from customer_profile import get_customer_profile

admin_password = getpass.getpass("Admin password: ")
customer1_password = getpass.getpass("Customer1 password: ")
customer2_password = customer1_password

records = []


def check(name, condition):

    status = "PASS" if condition else "FAIL"

    records.append({
        "test": name,
        "result": status
    })

    print(status, "|", name)


def denied(function, token):

    try:
        function(token)
        return False

    except PermissionError:
        return True


with tempfile.TemporaryDirectory() as folder:

    db = Path(folder) / "final_customer_test.sqlite3"

    with closing(auth.store.connect()) as source:

        with closing(sqlite3.connect(db)) as target:

            source.backup(target)

            columns = {
                row[1]
                for row in target.execute(
                    "PRAGMA table_info(access_users)"
                )
            }

            credential_fields = sorted(columns & {
                "password_hash",
                "password_salt",
                "salt",
                "hashed_password"
            })

            if not (
                {"password_hash", "hashed_password"}
                & set(credential_fields)
            ):
                raise SystemExit("Credential structure not recognized.")

            assignments = ", ".join(
                f"{field} = (SELECT {field} FROM access_users "
                "WHERE username = 'customer1')"
                for field in credential_fields
            )

            with target:
                target.execute(
                    "UPDATE access_users SET "
                    + assignments
                    + ", failed_attempts = 0, locked_until = 0 "
                    "WHERE username = 'customer2'"
                )

            print("Temporary Customer2 test credentials configured.")


    def test_connection():

        conn = sqlite3.connect(db)

        conn.row_factory = sqlite3.Row

        conn.execute("PRAGMA foreign_keys = ON")

        return conn

    with patch.object(
        auth.store,
        "connect",
        side_effect=test_connection
    ):

        admin = auth.login("admin", admin_password)

        customer1 = auth.login(
            "customer1", customer1_password
        )

        customer2 = auth.login(
            "customer2", customer2_password
        )

        if not all([admin, customer1, customer2]):

            raise SystemExit("Authentication failed")

        products1 = get_customer_products(customer1)

        products2 = get_customer_products(customer2)

        check(
            "Both customers can view product catalog",
            products1 == products2 and len(products1) > 0
        )

        check(
            "Catalog returns only permitted fields",
            all(set(p) == {
                "product_id", "name", "stock", "price"
            } for p in products1)
        )

        orders1 = get_customer_orders(customer1)

        orders2 = get_customer_orders(customer2)

        ids1 = {
            str(o["order_id"]) for o in orders1
        }

        ids2 = {
            str(o["order_id"]) for o in orders2
        }

        check(
            "Customer1 receives only own orders",
            ids1 == {"1234", "12345", "12346"}
        )

        check(
            "Customer2 receives only own orders",
            ids2 == {"12347", "12348", "12349"}
        )

        check(
            "Cross-customer order isolation",
            ids1.isdisjoint(ids2)
        )

        profile1 = get_customer_profile(customer1)

        profile2 = get_customer_profile(customer2)

        check(
            "Customer1 profile ownership",
            profile1["username"] == "customer1"
            and profile1["total_orders"] == len(orders1)
        )

        check(
            "Customer2 profile ownership",
            profile2["username"] == "customer2"
            and profile2["total_orders"] == len(orders2)
        )

        check(
            "Sensitive profile credentials excluded",
            all(set(p) == {
                "username", "role",
                "failed_attempts", "total_orders"
            } for p in [profile1, profile2])
        )

        product = products1[0]

        with closing(test_connection()) as conn, conn:

            conn.execute("""
                UPDATE products
                SET stock = stock + 5
                WHERE product_id = ?
            """, (product["product_id"],))

        updated = next(
            p for p in get_customer_products(customer1)
            if p["product_id"] == product["product_id"]
        )

        check(
            "Catalog reflects database stock changes",
            updated["stock"] == product["stock"] + 5
        )

        functions = [
            ("Product Catalog", get_customer_products),
            ("My Orders", get_customer_orders),
            ("My Profile", get_customer_profile)
        ]

        for name, function in functions:

            check(
                name + " unauthenticated access denied",
                denied(function, None)
            )

            check(
                name + " incorrect role access denied",
                denied(function, admin)
            )

        auth.logout(customer1)

        for name, function in functions:

            check(
                name + " revoked session rejected",
                denied(function, customer1)
            )

        auth.logout(customer2)

        auth.logout(admin)


df = pd.DataFrame(records)

output = Path("evaluation/final_regression")

output.mkdir(parents=True, exist_ok=True)

df.to_csv(
    output / "customer_security_tests.csv",
    index=False
)

print("\n" + "=" * 60)

print("FINAL CUSTOMER SECURITY TESTING")

print("=" * 60)

print("TOTAL TESTS:", len(df))

print("PASSED:", (df["result"] == "PASS").sum())

print("FAILED:", (df["result"] == "FAIL").sum())

print("Original database preserved.")

print("Security testing evidence saved successfully.")

