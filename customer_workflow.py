from orchestrator import run_request
from intelligent_response import generate_customer_reply

import secure_access as auth



from response_guard import verify_response


def apply_response_guard(result, stage):

    try:
        check = verify_response(
            result.get("response"),
            result.get("intent"),
            result.get("decision")
        )

    except Exception:
        check = {
            "allowed": False,
            "response": "Response blocked by security guard.",
            "reason": "Response validation failed",
            "masking_applied": False
        }

    result["response_guard_status"] = (
        "PASS" if check["allowed"] else "BLOCK"
    )

    result["response_guard_reason"] = check["reason"]
    result["masking_applied"] = check["masking_applied"]

    if not check["allowed"]:

        result["decision"] = "BLOCK"
        result["response"] = check["response"]
        result["trust_score"] = 0
        result["response_ai_used"] = False
        result["response_ai_model"] = None
        result["response_ai_tokens"] = 0
        result["response_ai_time"] = 0
        result["facts_preserved"] = False
        result["trace"] = []

        auth.write_audit(
            result["request_id"],
            "Response Guard",
            "Customer",
            "BLOCK",
            0,
            stage + ": " + check["reason"]
        )

        return False

    result["response"] = check["response"]

    return True


def run_intelligent_request(token, message):

    result = run_request(token, message)

    result["response_ai_used"] = False
    result["response_ai_model"] = None
    result["response_ai_tokens"] = 0
    result["response_ai_time"] = 0

    if not apply_response_guard(result, "Before AI"):
        return result

    # Never modify blocked or clarification responses
    if result.get("decision") != "ALLOW":
        return result

    verified_response = result["response"]

    reply = generate_customer_reply(
        result["intent"],
        verified_response
    )

    # Recheck authorization after AI processing
    try:
        auth.require_role(token, "customer")

    except PermissionError:

        result["decision"] = "BLOCK"
        result["response"] = "Session expired. Please log in again."
        result["trust_score"] = 0
        result["trace"] = []

        return result

    # Preserve verified information
    if verified_response not in reply["response"]:
        return result

    result["response"] = reply["response"]
    result["response_ai_used"] = reply["ai_used"]
    result["response_ai_model"] = reply["model"]
    result["response_ai_tokens"] = reply["generated_tokens"]
    result["response_ai_time"] = reply["processing_time"]
    result["facts_preserved"] = True

    apply_response_guard(result, "After AI")

    return result

