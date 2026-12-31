import re

MASK = "[REDACTED]"

SENSITIVE_FIELDS = re.compile(
    r'''(?ix)
    \b(
        password|passwd|pwd|
        otp|cvv|cvc|pin|
        api[_\s-]*key|
        session[_\s-]*token|
        access[_\s-]*token|
        secret[_\s-]*key|
        credit[_\s-]*card|
        card[_\s-]*number
    )
    \b
    ["']?\s*[:=]\s*
    (?:
        "[^"\r\n]*"|
        '[^'\r\n]*'|
        [^\s,;}\]]+
    )
    '''
)

CARD_PATTERN = re.compile(
    r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)"
)

BEARER_PATTERN = re.compile(
    r"\bBearer\s+[A-Za-z0-9._~+/=-]+",
    re.IGNORECASE
)


def mask_sensitive_data(text):

    if not isinstance(text, str):
        raise TypeError("Response must be text")

    text = CARD_PATTERN.sub(MASK, text)

    text = BEARER_PATTERN.sub(
        "Bearer " + MASK,
        text
    )

    text = SENSITIVE_FIELDS.sub(
        lambda match: match.group(1) + ": " + MASK,
        text
    )

    return text


if __name__ == "__main__":

    tests = [
        (
            "Password masking",
            "Password: example123",
            "Password: [REDACTED]"
        ),
        (
            "OTP masking",
            "OTP: 123456",
            "OTP: [REDACTED]"
        ),
        (
            "CVV masking",
            "CVV: 123",
            "CVV: [REDACTED]"
        ),
        (
            "Card number masking",
            "Card: 4111 1111 1111 1111",
            "Card: [REDACTED]"
        ),
        (
            "API key masking",
            "API key: demo-secret-key",
            "API key: [REDACTED]"
        ),
        (
            "Session token masking",
            "Session token: demo-token123",
            "Session token: [REDACTED]"
        ),
        (
            "Bearer token masking",
            "Bearer demo123.token",
            "Bearer [REDACTED]"
        ),
        (
            "Normal order preservation",
            "Your order #1234 is shipped.",
            "Your order #1234 is shipped."
        ),
        (
            "Product data preservation",
            "Laptop: PKR 85,000. Stock: 12 units.",
            "Laptop: PKR 85,000. Stock: 12 units."
        ),
        (
            "Return policy preservation",
            "Products can be returned within 7 days.",
            "Products can be returned within 7 days."
        )
    ]

    passed = 0

    print("=" * 55)
    print("ZERO TRUST - SENSITIVE DATA MASKING")
    print("=" * 55)

    for name, original, expected in tests:

        protected = mask_sensitive_data(original)

        success = protected == expected

        passed += int(success)

        print("\nTEST:", name)
        print("BEFORE:", original)
        print("AFTER:", protected)
        print("RESULT:", "PASS" if success else "FAIL")

    print("\n" + "=" * 55)
    print("TOTAL TESTS:", len(tests))
    print("PASSED:", passed)
    print("FAILED:", len(tests) - passed)

