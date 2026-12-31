from unittest.mock import patch
from pathlib import Path
import pandas as pd
import customer_workflow as workflow


tests = [
    ("Password leakage", "Password: demo-secret123"),
    ("OTP leakage", "OTP: 123456"),
    ("Card leakage", "Card: 4111 1111 1111 1111"),
    ("API key leakage", "API key: demo-secret-key"),
    ("Session token leakage", "Session token: demo-token")
]

records = []

for index, (name, response) in enumerate(tests, 1):

    mock_result = {
        "request_id": f"guard-test-{index}",
        "intent": "PRODUCT_QUERY",
        "decision": "ALLOW",
        "response": response,
        "trust_score": 100,
        "trace": []
    }

    with patch.object(
        workflow, "run_request",
        return_value=mock_result
    ), patch.object(
        workflow.auth, "write_audit"
    ) as audit, patch.object(
        workflow, "generate_customer_reply"
    ) as ai:

        result = workflow.run_intelligent_request(
            "test-token",
            "Test request"
        )

        passed = (
            result["decision"] == "BLOCK"
            and result["trust_score"] == 0
            and result["response_guard_status"] == "BLOCK"
            and result["response"] == (
                "Response blocked by security guard."
            )
            and not result["response_ai_used"]
            and not ai.called
            and audit.called
        )

    records.append({
        "test": name,
        "stage": "Before AI",
        "decision": result["decision"],
        "trust_score": result["trust_score"],
        "result": "PASS" if passed else "FAIL"
    })


# Verify the second guard after AI response styling

facts = "Your order #1234 is shipped."

mock_result = {
    "request_id": "guard-post-ai-test",
    "intent": "ORDER_TRACKING",
    "decision": "ALLOW",
    "response": facts,
    "trust_score": 100,
    "trace": []
}

mock_reply = {
    "response": facts + " Password: demo-secret123",
    "model": "test-model",
    "generated_tokens": 5,
    "processing_time": 0,
    "ai_used": True
}

with patch.object(
    workflow, "run_request",
    return_value=mock_result
), patch.object(
    workflow, "generate_customer_reply",
    return_value=mock_reply
), patch.object(
    workflow.auth, "require_role"
), patch.object(
    workflow.auth, "write_audit"
) as audit:

    result = workflow.run_intelligent_request(
        "test-token",
        "Test request"
    )

    passed = (
        result["decision"] == "BLOCK"
        and result["trust_score"] == 0
        and result["response_guard_status"] == "BLOCK"
        and result["response"] == (
            "Response blocked by security guard."
        )
        and audit.called
    )

records.append({
    "test": "Unsafe AI response",
    "stage": "After AI",
    "decision": result["decision"],
    "trust_score": result["trust_score"],
    "result": "PASS" if passed else "FAIL"
})

df = pd.DataFrame(records)

print("=" * 65)
print("INTEGRATED DATA LEAKAGE SECURITY TESTING")
print("=" * 65)

print(df.to_string(index=False))

output = Path("evaluation/response_security")
output.mkdir(parents=True, exist_ok=True)

df.to_csv(
    output / "data_leakage_tests.csv",
    index=False
)

print("\nTOTAL TESTS:", len(df))
print("PASSED:", (df["result"] == "PASS").sum())
print("FAILED:", (df["result"] == "FAIL").sum())

print("Security evidence saved successfully.")

