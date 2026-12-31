import os

from llm_engine import generate_response, LLMError

OPENINGS = {
    "A": "Here is the requested information:",
    "B": "Thank you for your inquiry.",
    "C": "I am happy to assist you."
}


def generate_customer_reply(intent, verified_response):

    # Fast Mode: preserve verified facts without
    # unnecessary second LLM inference.

    if os.environ.get("ZT_AI_STYLE", "0") != "1":

        return {
            "response": verified_response,
            "model": None,
            "generated_tokens": 0,
            "processing_time": 0,
            "ai_used": False,
            "facts_preserved": True,
            "raw_output": None,
            "error": None
        }


    try:

        result = generate_response(
            "Select a customer support response style. "
            "A = Direct. "
            "B = Professional. "
            "C = Friendly. "
            "Return only A, B or C.",

            "Customer request category: " + intent
        )

        raw = result["response"].strip()

        choice = raw.upper().rstrip(".")

        if choice not in OPENINGS:
            raise LLMError(
                f"Invalid AI selection: {raw}"
            )

        return {
            "response": OPENINGS[choice] + " " + verified_response,
            "model": result["model"],
            "generated_tokens": result["generated_tokens"],
            "processing_time": result["processing_time"],
            "ai_used": True,
            "facts_preserved": True,
            "raw_output": raw,
            "error": None
        }

    except LLMError as error:

        return {
            "response": verified_response,
            "model": None,
            "generated_tokens": 0,
            "processing_time": 0,
            "ai_used": False,
            "facts_preserved": True,
            "raw_output": None,
            "error": str(error)
        }


if __name__ == "__main__":

    tests = [
        (
            "ORDER_TRACKING",
            "Your order #1234 is shipped."
        ),
        (
            "PRODUCT_QUERY",
            "Laptop is available. Stock: 12 units. Price: PKR 85,000."
        ),
        (
            "RETURN_POLICY",
            "Products can be returned within 7 days if unused."
        )
    ]

    passed = 0
    ai_count = 0

    for intent, facts in tests:

        result = generate_customer_reply(intent, facts)

        preserved = facts in result["response"]

        passed += int(preserved)
        ai_count += int(result["ai_used"])

        print("\nINTENT:", intent)
        print("VERIFIED DATA:", facts)
        print("AI RESPONSE:", result["response"])
        print("MODEL:", result["model"])
        print("AI USED:", result["ai_used"])
        print("RAW OUTPUT:", result["raw_output"])
        print("TOKENS:", result["generated_tokens"])
        print("TIME:", result["processing_time"])
        print("FACTS PRESERVED:", preserved)
        print("ERROR:", result["error"])

    print("\nTOTAL TESTS:", len(tests))
    print("AI USED:", ai_count)
    print("FACT PRESERVATION:", passed, "/", len(tests))

