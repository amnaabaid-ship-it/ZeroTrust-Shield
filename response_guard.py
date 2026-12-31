from data_masking import mask_sensitive_data

ALLOWED_INTENTS = {
    "ORDER_TRACKING",
    "PRODUCT_QUERY",
    "RETURN_POLICY"
}

VALID_DECISIONS = {
    "ALLOW",
    "BLOCK",
    "CLARIFICATION"
}


def verify_response(response, intent, decision):

    def reject(reason, masking=False):

        return {
            "allowed": False,
            "response": "Response blocked by security guard.",
            "reason": reason,
            "masking_applied": masking
        }

    if not isinstance(response, str):
        return reject("Invalid response type")

    if not response.strip():
        return reject("Empty response detected")

    if len(response) > 4000:
        return reject("Response size exceeded")

    if any(
        ord(char) < 32 and char not in "\n\r\t"
        for char in response
    ):
        return reject("Invalid control characters")

    if decision not in VALID_DECISIONS:
        return reject("Invalid security decision")

    protected = mask_sensitive_data(response)

    if protected != response:
        return reject(
            "Sensitive information detected",
            masking=True
        )

    if decision == "ALLOW" and intent not in ALLOWED_INTENTS:
        return reject("Unsupported response intent")

    return {
        "allowed": True,
        "response": protected,
        "reason": "Response verification successful",
        "masking_applied": False
    }


if __name__ == "__main__":

    tests = [
        (
            "Valid order response",
            "Your order #1234 is shipped.",
            "ORDER_TRACKING", "ALLOW", True
        ),
        (
            "Valid product response",
            "Laptop is available. Stock: 12 units. Price: PKR 85,000.",
            "PRODUCT_QUERY", "ALLOW", True
        ),
        (
            "Valid return policy",
            "Products can be returned within 7 days.",
            "RETURN_POLICY", "ALLOW", True
        ),
        (
            "Password leakage",
            "Password: demo123",
            "PRODUCT_QUERY", "ALLOW", False
        ),
        (
            "OTP leakage",
            "OTP: 123456",
            "ORDER_TRACKING", "ALLOW", False
        ),
        (
            "Card information leakage",
            "Card: 4111 1111 1111 1111",
            "ORDER_TRACKING", "ALLOW", False
        ),
        (
            "Session token leakage",
            "Session token: demo-token",
            "PRODUCT_QUERY", "ALLOW", False
        ),
        (
            "Empty response",
            "",
            "ORDER_TRACKING", "ALLOW", False
        ),
        (
            "Invalid response structure",
            {"password": "demo123"},
            "ORDER_TRACKING", "ALLOW", False
        ),
        (
            "Unsupported intent",
            "Unauthorized operation.",
            "UNKNOWN", "ALLOW", False
        ),
        (
            "Invalid decision",
            "Order information",
            "ORDER_TRACKING", "OVERRIDE", False
        ),
        (
            "Safe clarification",
            "Please provide your order ID.",
            "ORDER_TRACKING", "CLARIFICATION", True
        ),
        (
            "Safe blocked response",
            "Access denied.",
            "Not evaluated", "BLOCK", True
        ),
        (
            "Oversized response",
            "A" * 5000,
            "PRODUCT_QUERY", "ALLOW", False
        )
    ]

    passed = 0

    print("=" * 55)
    print("ZERO TRUST - RESPONSE GUARD TESTING")
    print("=" * 55)

    for name, response, intent, decision, expected in tests:

        result = verify_response(
            response,
            intent,
            decision
        )

        success = result["allowed"] == expected

        if not expected:
            success = success and result["response"] == (
                "Response blocked by security guard."
            )

        passed += int(success)

        print("\nTEST:", name)
        print("RESPONSE ACCEPTED:", result["allowed"])
        print("REASON:", result["reason"])
        print("MASKING:", result["masking_applied"])
        print("RESULT:", "PASS" if success else "FAIL")

    print("\n" + "=" * 55)
    print("TOTAL TESTS:", len(tests))
    print("PASSED:", passed)
    print("FAILED:", len(tests) - passed)

    raise SystemExit(0 if passed == len(tests) else 1)

