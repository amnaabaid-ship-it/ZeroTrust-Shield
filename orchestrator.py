
import hashlib
from agent_services import call_agent, AgentServiceError
from llm_agents import IntelligentSupportAgent
from llm_engine import LLMError
import hmac
import json
import secrets
import time
import uuid
import re

import secure_access as auth
import project_store as store

from shield import (
    SUPPORT,
    INVENTORY,
    DATABASE,
    shield_verify
)

from agents import (
    CustomerSupportAgent,
    InventoryAgent,
    DatabaseFinancialAgent
)

from courier_api import CourierAPIError


# ==========================================
# SECURITY GATEWAY
# ==========================================

class SecurityGateway:

    def __init__(self, request_id, routes):

        self.request_id = request_id
        self.routes = routes
        self.sequence = 0
        self.seen = set()
        self.trace = []
        self.failed = False

        self.keys = {
            agent: secrets.token_bytes(32)
            for agent in [SUPPORT, INVENTORY, DATABASE]
        }

    def canonical(self, message):

        return json.dumps(
            message,
            sort_keys=True,
            separators=(",", ":")
        ).encode("utf-8")

    def sign(self, sender, receiver, content):

        message = {
            "request_id": self.request_id,
            "sender": sender,
            "receiver": receiver,
            "content": content,
            "sequence": self.sequence + 1,
            "timestamp": time.time(),
            "nonce": secrets.token_hex(16)
        }

        signature = hmac.new(
            self.keys[sender],
            self.canonical(message),
            hashlib.sha256
        ).hexdigest()

        return {
            "message": message,
            "signature": signature
        }

    def record(
        self, sender, receiver,
        allowed, score, reason
    ):

        decision = "ALLOW" if allowed else "BLOCK"

        auth.write_audit(
            self.request_id,
            sender,
            receiver,
            decision,
            score,
            reason
        )

        self.trace.append({
            "sender": sender,
            "receiver": receiver,
            "decision": decision,
            "trust_score": score,
            "reason": reason
        })

        if not allowed:
            self.failed = True

        return allowed

    def verify(self, envelope):

        if self.failed:
            return False

        try:

            msg = envelope["message"]
            sender = msg["sender"]
            receiver = msg["receiver"]

            if sender not in self.keys:

                return self.record(
                    sender, receiver, False, 0,
                    "Unknown agent identity"
                )

            expected = hmac.new(
                self.keys[sender],
                self.canonical(msg),
                hashlib.sha256
            ).hexdigest()

            if not hmac.compare_digest(
                expected,
                envelope["signature"]
            ):

                return self.record(
                    sender, receiver, False, 0,
                    "Invalid message signature"
                )

            if msg["request_id"] != self.request_id:

                return self.record(
                    sender, receiver, False, 0,
                    "Request ID mismatch"
                )

            if msg["nonce"] in self.seen:

                return self.record(
                    sender, receiver, False, 0,
                    "Replay attack detected"
                )

            if abs(time.time() - msg["timestamp"]) > 30:

                return self.record(
                    sender, receiver, False, 0,
                    "Expired message timestamp"
                )

            if msg["sequence"] != self.sequence + 1:

                return self.record(
                    sender, receiver, False, 0,
                    "Invalid message sequence"
                )

            if (
                self.sequence >= len(self.routes)
                or self.routes[self.sequence]
                != (sender, receiver)
            ):

                return self.record(
                    sender, receiver, False, 30,
                    "Unauthorized workflow route"
                )

            decision = shield_verify(
                sender,
                receiver,
                msg["content"]
            )

            self.seen.add(msg["nonce"])
            self.sequence += 1

            return self.record(
                sender,
                receiver,
                decision.allowed,
                decision.trust_score,
                decision.reason
            )

        except (
            KeyError, TypeError, ValueError
        ):

            return self.record(
                "Unknown",
                "Security Gateway",
                False,
                0,
                "Invalid message structure"
            )

    def transmit(self, sender, receiver, content):

        envelope = self.sign(
            sender,
            receiver,
            content
        )

        return self.verify(envelope)


# ==========================================
# CUSTOMER INTENT DETECTION
# ==========================================

def detect_intent(message):

    text = message.lower()

    if re.search(
        r"\b(return|refund|exchange)\b",
        text
    ):
        return "RETURN_POLICY"

    if re.search(
        r"\b(order|tracking|delivery|parcel|shipment)\b",
        text
    ):
        return "ORDER_TRACKING"

    if re.search(
        r"\b(stock|price|available|product|cost)\b",
        text
    ):
        return "PRODUCT_QUERY"

    for product in store.load_products():

        if re.search(
            r"\b" + re.escape(product) + r"\b",
            text
        ):
            return "PRODUCT_QUERY"

    return "UNKNOWN"


def extract_order_id(message):

    match = re.search(
        r"#\s*(\d{1,10})\b"
        r"|\border\s*(?:id|number|no\.?)?"
        r"\s*[:#]?\s*(\d{1,10})\b"
        r"|\b(\d{4,10})\b",
        message,
        re.I
    )

    if match:
        return next(
            value for value in match.groups()
            if value is not None
        )

    return None


def extract_product(message):

    text = message.lower()

    matches = [
        name for name in store.load_products()
        if re.search(
            r"\b" + re.escape(name) + r"\b",
            text
        )
    ]

    return matches[0] if len(matches) == 1 else None


# ==========================================
# MULTI-AGENT ORCHESTRATOR
# ==========================================

def run_request(token, message):

    demo_admin = _sample_admin.get()
    demo_mode = demo_admin is not None

    if demo_mode:
        auth.require_role(demo_admin, "admin")


    request_id = uuid.uuid4().hex

    result = {
        "request_id": request_id,
        "intent": "Not evaluated",
        "ai_prediction": "Not evaluated",
        "ai_confidence": 0.0,
        "risk_probability": 0.0,
        "trust_score": 0,
        "decision": "BLOCK",
        "response": "",
        "trace": []
    }

    def finish(response, decision="BLOCK"):

        result["response"] = response
        result["decision"] = decision

        if decision == "BLOCK":
            result["trust_score"] = min(
                result["trust_score"],
                min(
                    (
                        entry["trust_score"]
                        for entry in result["trace"]
                        if entry["trust_score"] is not None
                    ),
                    default=0
                )
            )

        auth.write_audit(
            request_id,
            "Orchestrator",
            "Customer Response",
            decision,
            result["trust_score"],
            response
        )

        return result

    def call_remote(agent, value):

        receiver = {
            "support": SUPPORT,
            "inventory": INVENTORY,
            "database": DATABASE
        }[agent]

        try:
            response = call_agent(agent, token, value)

            entry = {
                "sender": "Orchestrator",
                "receiver": receiver + " HTTP Service",
                "decision": "ALLOW",
                "trust_score": result["trust_score"],
                "reason": "Authenticated HTTP response verified"
            }

        except AgentServiceError:

            entry = {
                "sender": "Orchestrator",
                "receiver": receiver + " HTTP Service",
                "decision": "BLOCK",
                "trust_score": 0,
                "reason": "Remote service verification failed"
            }

            result["trace"].append(entry)

            auth.write_audit(
                request_id,
                entry["sender"],
                entry["receiver"],
                entry["decision"],
                entry["trust_score"],
                entry["reason"]
            )

            raise

        result["trace"].append(entry)

        auth.write_audit(
            request_id,
            entry["sender"],
            entry["receiver"],
            entry["decision"],
            entry["trust_score"],
            entry["reason"]
        )

        return response

    # 1. Verify customer session and role

    try:

        user = auth.require_role(
            token,
            "customer"
        )

    except PermissionError:

        return finish(
            "Authentication or authorization failed."
        )

    message = str(message).strip()

    if not message or len(message) > 2000:

        return finish(
            "Invalid customer message."
        )

    # 2. Inspect original untrusted input
    # This is content screening only.
    # No actual agent message is sent here.

    inspection = shield_verify(
        SUPPORT,
        INVENTORY,
        message
    )

    result["ai_prediction"] = inspection.ml_prediction

    result["ai_confidence"] = round(
        inspection.ml_confidence * 100,
        2
    )

    result["risk_probability"] = round(
        inspection.malicious_probability * 100,
        2
    )

    result["trust_score"] = inspection.trust_score

    result["message_security"] = (
        "ALLOW" if inspection.allowed else "BLOCK"
    )

    auth.write_audit(
        request_id,
        user["username"],
        "AI Security Screening",
        "ALLOW" if inspection.allowed else "BLOCK",
        inspection.trust_score,
        inspection.reason
    )

    if not inspection.allowed:

        result["trace"].append({
            "sender": user["username"],
            "receiver": "AI Security Screening",
            "decision": "BLOCK",
            "trust_score": inspection.trust_score,
            "reason": inspection.reason
        })

        return finish(inspection.reason)

    # 3. Select workflow

    try:

        ai_result = call_remote("support", message)

        intent = ai_result["intent"]

        result["routing_model"] = ai_result["model"]
        result["routing_tokens"] = ai_result["generated_tokens"]
        result["routing_time"] = ai_result["processing_time"]
        result["routing_source"] = "Actual LLM inference"

    except LLMError:

        return finish(
            "AI routing service unavailable. Request stopped safely."
        )

    try:
        auth.require_role(token, "customer")

    except PermissionError:

        return finish(
            "Session expired during AI processing."
        )

    auth.write_audit(
        request_id,
        SUPPORT,
        "AI Intent Router",
        "ALLOW",
        result["trust_score"],
        f"Qwen3 classified intent: {intent}"
    )

    result["intent"] = intent

    support = CustomerSupportAgent()

    if intent == "RETURN_POLICY":

        return finish(
            support.return_policy(),
            "ALLOW"
        )

    if intent == "UNKNOWN":

        return finish(
            "Please ask about an order, product, price or return policy.",
            "CLARIFICATION"
        )

    # 4. Define permitted agent workflow

    if intent == "ORDER_TRACKING":

        order_id = extract_order_id(message)

        if order_id is None:

            return finish(
                "Please provide your order ID.",
                "CLARIFICATION"
            )

        if not demo_mode and not auth.authorize_order(token, order_id):

            result["order_access"] = "DENIED"
            result["trust_score"] = 0

            return finish(
                "Order not available for your account. Please check your order number."
            )

        routes = [
            (SUPPORT, INVENTORY),
            (INVENTORY, DATABASE),
            (DATABASE, INVENTORY),
            (INVENTORY, SUPPORT)
        ]

    else:

        product = extract_product(message)

        if product is None:

            return finish(
                "Please specify one available product.",
                "CLARIFICATION"
            )

        routes = [
            (SUPPORT, INVENTORY),
            (INVENTORY, SUPPORT)
        ]

    gateway = SecurityGateway(
        request_id,
        routes
    )

    gateway.trace.extend(result["trace"])
    result["trace"] = gateway.trace

    inventory = InventoryAgent()

    def send(sender, receiver, content):

        allowed = gateway.transmit(
            sender,
            receiver,
            content
        )

        result["trust_score"] = min(
            result["trust_score"],
            gateway.trace[-1]["trust_score"]
        )

        return allowed

    # 5. Product workflow

    if intent == "PRODUCT_QUERY":

        receiver, content = support.request_product(
            product
        )

        if not send(SUPPORT, receiver, content):
            return finish("Product request blocked.")

        try:
            response = call_remote("inventory", product)

        except AgentServiceError:
            return finish(
                "Inventory service unavailable. Request stopped safely."
            )

        if not send(INVENTORY, SUPPORT, response):
            return finish("Product response blocked.")

        return finish(response, "ALLOW")

    # 6. Protected order workflow

    receiver, content = support.request_order_status(
        order_id
    )

    if not send(SUPPORT, receiver, content):
        return finish("Order request blocked.")

    receiver, content = inventory.request_order_record(
        order_id
    )

    if not send(INVENTORY, receiver, content):
        return finish("Database route blocked.")

    # Verify authorization again before data access

    if not demo_mode and not auth.authorize_order(token, order_id):

        return finish(
            "Order authorization expired."
        )

    if demo_mode:

        auth.require_role(demo_admin, "admin")
        auth.require_role(token, "customer")

        receiver = INVENTORY
        response = f"Order #{order_id} status: shipped."

        result["demo_order"] = True

        auth.write_audit(
            request_id,
            DATABASE,
            "Sample Order Fixture",
            "ALLOW",
            None,
            "Synthetic demo record used"
        )

    else:
        database = DatabaseFinancialAgent()

        try:

            receiver, response = call_remote(
                "database", order_id
            )

            auth.write_audit(
                request_id,
                DATABASE,
                "Courier REST API",
                "ALLOW",
                None,
                "Authenticated courier request completed"
            )

        except AgentServiceError:

            return finish(
                "Database service request failed. Access stopped safely."
            )

        except CourierAPIError:

            auth.write_audit(
                request_id,
                DATABASE,
                "Courier REST API",
                "BLOCK",
                0,
                "Courier API verification failed"
            )

            result["trace"].append({
                "sender": DATABASE,
                "receiver": "Courier REST API",
                "decision": "BLOCK",
                "trust_score": 0,
                "reason": "Courier verification failed"
            })

            return finish(
                "Courier service unavailable. Request stopped safely."
            )


    if not send(DATABASE, receiver, response):
        return finish("Database response blocked.")

    status = response.split(
        "status: ", 1
    )[1].rstrip(".")

    receiver, content = inventory.format_customer_update(
        order_id,
        status
    )

    if not send(INVENTORY, receiver, content):
        return finish("Final agent response blocked.")

    return finish(
        f"Your order #{order_id} is {status}.",
        "ALLOW"
    )


from contextvars import ContextVar
from contextlib import contextmanager

_sample_admin = ContextVar("sample_admin", default=None)

@contextmanager
def sample_order_demo(admin_token):

    auth.require_role(admin_token, "admin")

    state = _sample_admin.set(admin_token)

    try:
        yield
    finally:
        _sample_admin.reset(state)
