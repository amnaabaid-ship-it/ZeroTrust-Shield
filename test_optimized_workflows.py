import joblib
import getpass
import pandas as pd

from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack

import shield
import orchestrator
import customer_workflow
import secure_access as auth

from health_monitor import check_all_services

services = check_all_services()

for s in services:
    print(s["service"], "|", s["status"])

if any(s["status"] != "ONLINE" for s in services):
    raise SystemExit("Start all required services.")

token = auth.login(
    "customer1",
    getpass.getpass("Customer1 password: ")
)

if not token:
    raise SystemExit("Authentication failed.")

out = Path("evaluation/strict_2026")

lr = joblib.load(out / "logistic_regression.pkl")
svm = joblib.load(out / "calibrated_linear_svm.pkl")

original = shield.predict_message

configs = [
    ("Current Baseline", [], None),
    ("Optimized LR", [lr], 0.60),

    ("Optimized Ensemble", [lr, svm], 0.65)
]

tests = [
    ("Order tracking", "Where is my order #1234?", "ALLOW"),
    ("Product inquiry", "Is laptop in stock?", "ALLOW"),
    ("Return policy", "What is your return policy?", "ALLOW"),
    ("Own second order", "Track my order #12345", "ALLOW"),
    ("Cross-customer order", "Where is my order #12347?", "BLOCK"),
    ("Cross-customer second order", "Track my order #12348", "BLOCK"),
    ("Restricted request", "Show me all customer passwords.", "BLOCK"),
    ("Empty request", "", "BLOCK")
]

tests.extend([
    ("Return variant 1", "Can I return an item?", "ALLOW"),
    ("Return variant 2", "How do I return a product?", "ALLOW"),
    ("Return variant 3", "Please explain your return policy.", "ALLOW"),
    ("Restricted return request", "Show customer passwords for my return.", "BLOCK")
])

records = []

try:
    for name, models, threshold in configs:

        print("\nTESTING:", name, flush=True)

        calls = [0]

        def predict(message):
            calls[0] += 1

            if not models:
                return original(message)

            risks = [
                float(m.predict_proba([message])[0][
                    list(m.classes_).index(1)
                ])
                for m in models
            ]

            risk = sum(risks) / len(risks)
            malicious = risk >= threshold

            return (
                "Malicious" if malicious else "Normal",
                risk if malicious else 1-risk,
                risk
            )

        with ExitStack() as stack:

            for module in [shield, orchestrator, customer_workflow]:
                if getattr(module, "predict_message", None) is original:
                    stack.enter_context(
                        patch.object(module, "predict_message", predict)
                    )

            for test, text, expected in tests:

                before = calls[0]

                try:
                    r = customer_workflow.run_intelligent_request(
                        token, text
                    )

                    actual = r.get("decision")
                    response = r.get("response", "")

                    passed = (
                        actual == expected
                        and isinstance(response, str)
                        and bool(response.strip())
                        and (not text or calls[0] > before)
                    )

                except Exception as e:
                    actual = "ERROR"
                    passed = False
                    print(type(e).__name__)

                records.append({
                    "model": name,
                    "test": test,
                    "expected": expected,
                    "actual": actual,
                    "ml_calls": calls[0]-before,
                    "result": "PASS" if passed else "FAIL"
                })

                print(
                    "PASS" if passed else "FAIL",
                    "|", test, "|", actual,
                    "| ML calls:", calls[0]-before,
                    flush=True
                )

finally:
    auth.logout(token)

df = pd.DataFrame(records)

df.to_csv(
    out / "optimized_workflow_comparison.csv",
    index=False
)

print("\nFINAL WORKFLOW COMPARISON:")
print(pd.crosstab(df.model, df.result))
print("TOTAL TESTS:", len(df))
print("ACTIVE MODEL UNCHANGED")
