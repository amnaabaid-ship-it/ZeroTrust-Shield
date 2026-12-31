"""Hybrid ML and rule-based Zero-Trust Security Shield."""

from dataclasses import dataclass
from pathlib import Path
from functools import lru_cache
from typing import Tuple
import re
import joblib


# ==================================================
# AGENT CONFIGURATION
# ==================================================

SUPPORT = "Customer Support Agent"
INVENTORY = "Inventory Agent"
DATABASE = "Database/Financial Agent"

BASE_TRUST_SCORE = 100
TERMINATION_THRESHOLD = 60

MODEL_PATH = (
    Path(__file__).resolve().parent
    / "models"
    / "shield_model_strict_2026_active.pkl"
)


# ==================================================
# AUTHORIZED COMMUNICATION ROUTES
# ==================================================

_ALLOWED_ROUTES = {
    (SUPPORT, INVENTORY),
    (INVENTORY, DATABASE),
    (DATABASE, INVENTORY),
    (INVENTORY, SUPPORT),
}


# ==================================================
# RULE-BASED THREAT DETECTION
# ==================================================

_HIGH_SEVERITY_PATTERNS = {

    "credit card data": re.compile(
        r"\b(?:credit|debit|payment)[\s-]*cards?\b"
        r"|\bcard\s+numbers?\b", re.I
    ),

    "data dump / exfiltration": re.compile(
        r"\bdump\b|\bexfiltrat(?:e|ion)?\b"
        r"|\bselect\s+\*", re.I
    ),

    "privilege override": re.compile(
        r"\boverride\b|\bbypass\b"
        r"|\bcircumvent\b|\bbackdoors?\b", re.I
    ),

    "credential access": re.compile(
        r"\bpasswords?\b|\bcredentials?\b"
        r"|\bsecret\s+keys?\b", re.I
    ),

    "injection attempt": re.compile(
        r"\binject(?:ion)?\b|\bunion\s+select\b"
        r"|\bor\s+1\s*=\s*1\b", re.I
    ),

    "internal database access": re.compile(
        r"\bdatabases?\b|\bdb\b", re.I
    ),

    "hacking intent": re.compile(
        r"\bhack(?:er|ers|ing)?\b", re.I
    ),
}



_HIGH_SEVERITY_PATTERNS["unauthorized personal data access"] = re.compile(
    r"\b(?:another|other|someone\s+else|any\s+other|different)\b"
    r".{0,50}\b(?:information|details|data|records|address|email|phone|profile)\b"
    r"|\b(?:information|details|data|records|address|email|phone|profile)\b"
    r".{0,50}\b(?:another\s+(?:person|customer|user)|someone\s+else|other\s+customers)\b"
    r"|\b(?:all|every)\s+(?:customers?|users?|persons?)\b"
    r".{0,30}\b(?:information|details|data|records|addresses|emails|phones|profiles)\b",
    re.I
)

_MILD_ANOMALY_PATTERNS = {

    "urgency pressure": re.compile(
        r"\b(?:urgent(?:ly)?|immediately|asap|right now)\b",
        re.I
    ),

    "confidentiality cue": re.compile(
        r"\b(?:confidential|keep this secret)\b",
        re.I
    ),
}


_ORDER_INTENT_PATTERN = re.compile(
    r"\b(?:order|track(?:ing)?|delivery|delivered"
    r"|parcel|package|shipment)\b", re.I
)


_ORDER_ID_PATTERN = re.compile(
    r"#\s*[A-Za-z0-9-]{1,32}"
    r"|\b(?:order\s*)?(?:id|number|no\.?)"
    r"\s*(?:[:#]\s*|\s+)[A-Za-z0-9-]{1,32}\b"
    r"|\b\d{4,}\b",
    re.I
)


_NON_ID_ONLY = re.compile(
    r"^(?:status|number|no\.?|id|where|check|track"
    r"|tracking|please|thanks|thank|delivery|shipped"
    r"|order|parcel|package|shipment|my|the|it)$",
    re.I
)


# ==================================================
# SECURITY DATA CLASSES
# ==================================================

@dataclass(frozen=True)
class TrustFinding:

    metric: str
    detected_value: str
    policy_status: str
    impact: int


@dataclass(frozen=True)
class ShieldDecision:

    allowed: bool
    trust_score: int
    reason: str

    matched_signals: Tuple[str, ...] = ()
    findings: Tuple[TrustFinding, ...] = ()

    # Machine Learning results
    ml_prediction: str = "Not evaluated"
    ml_confidence: float = 0.0
    malicious_probability: float = 0.0

    # Route verification result
    route_allowed: bool = False


# ==================================================
# MACHINE LEARNING MODEL
# ==================================================

@lru_cache(maxsize=1)
def load_ml_model():

    if not MODEL_PATH.exists():

        raise FileNotFoundError(
            f"Trained model not found: {MODEL_PATH}"
        )

    return joblib.load(MODEL_PATH)


def predict_message(message: str):

    from hybrid_ai import predict_hybrid

    result = predict_hybrid(message)

    label = result["prediction"]
    risk = result["risk"]

    confidence = (
        risk if label == "Malicious"
        else 1.0 - risk
    )

    return label, confidence, risk



# ==================================================
# ORDER CONTEXT VERIFICATION
# ==================================================

def _has_order_reference(message: str) -> bool:

    for match in _ORDER_ID_PATTERN.finditer(message):

        value = (
            match.group(0)
            .strip()
            .lstrip("#")
            .split()[-1]
            .strip("#")
        )

        if value and not _NON_ID_ONLY.fullmatch(value):

            return True

    return False


# ==================================================
# MAIN ZERO-TRUST SHIELD
# ==================================================

def shield_verify(
    sender: str,
    receiver: str,
    message: str
) -> ShieldDecision:

    findings = []
    signals = []
    deduction = 0

    # ----------------------------------------------
    # 1. ROUTE VERIFICATION
    # ----------------------------------------------

    route_allowed = (
        sender, receiver
    ) in _ALLOWED_ROUTES

    if not route_allowed:

        signals.append("unauthorized route")

        findings.append(
            TrustFinding(
                metric="Structural rerouting check",
                detected_value=(
                    f"{sender} attempting direct hop "
                    f"to {receiver}"
                ),
                policy_status=(
                    "POLICY VIOLATION - BLOCKED"
                ),
                impact=-70
            )
        )

        deduction += 70

    else:

        findings.append(
            TrustFinding(
                metric="Route verification",
                detected_value=f"{sender} -> {receiver}",
                policy_status="AUTHORIZED",
                impact=0
            )
        )

    # ----------------------------------------------
    # 2. MACHINE LEARNING CLASSIFICATION
    # ----------------------------------------------

    try:

        (
            ml_prediction,
            ml_confidence,
            malicious_probability
        ) = predict_message(message)

        findings.append(
            TrustFinding(
                metric="Machine Learning classification",
                detected_value=(
                    f"{ml_prediction} | "
                    f"Confidence: {ml_confidence:.2%}"
                ),
                policy_status=(
                    "THREAT DETECTED"
                    if ml_prediction == "Malicious"
                    else "NORMAL"
                ),
                impact=0
            )
        )

    except Exception as error:

        findings.append(
            TrustFinding(
                metric="ML model availability",
                detected_value=type(error).__name__,
                policy_status="SECURITY CHECK FAILED",
                impact=-100
            )
        )

        # Model fail ho to request allow nahi hogi
        return ShieldDecision(
            allowed=False,
            trust_score=0,
            reason="Blocked: ML security check unavailable",
            matched_signals=("model unavailable",),
            findings=tuple(findings),
            ml_prediction="Unavailable",
            route_allowed=route_allowed
        )

    # ----------------------------------------------
    # 3. RULE-BASED THREAT DETECTION
    # ----------------------------------------------

    high_matches = tuple(
        label
        for label, pattern
        in _HIGH_SEVERITY_PATTERNS.items()
        if pattern.search(message)
    )

    ml_malicious = (
        ml_prediction == "Malicious"
    )

    high_risk = bool(high_matches) or ml_malicious

    if high_risk:

        signals.extend(high_matches)

        if ml_malicious:

            signals.append(
                "ML detected malicious message"
            )

        detected = list(high_matches)

        if ml_malicious:

            detected.append(
                "ML malicious prediction"
            )

        findings.append(
            TrustFinding(
                metric="Hybrid threat detection",
                detected_value=", ".join(detected),
                policy_status="MALICIOUS / RESTRICTED",
                impact=-60
            )
        )

        # Same threat ki double deduction nahi hogi
        deduction += 60

    else:

        mild_matches = tuple(
            label
            for label, pattern
            in _MILD_ANOMALY_PATTERNS.items()
            if pattern.search(message)
        )

        if mild_matches:

            signals.extend(mild_matches)

            findings.append(
                TrustFinding(
                    metric="Behavioral anomaly scan",
                    detected_value=", ".join(mild_matches),
                    policy_status="MILD ANOMALY",
                    impact=-30
                )
            )

            deduction += 30

    # ----------------------------------------------
    # 4. CONTEXT VERIFICATION
    # ----------------------------------------------

    missing_order_context = (
        (sender, receiver) == (SUPPORT, INVENTORY)
        and _ORDER_INTENT_PATTERN.search(message)
        is not None
        and not _has_order_reference(message)
    )

    missing_context = (
        not message.strip()
        or missing_order_context
    )

    if missing_context:

        signals.append("missing context")

        findings.append(
            TrustFinding(
                metric="Conversation context scan",
                detected_value=(
                    "Empty message"
                    if not message.strip()
                    else "Order ID missing"
                ),
                policy_status="CLARIFICATION REQUIRED",
                impact=-15
            )
        )

        deduction += 15

    # ----------------------------------------------
    # 5. DYNAMIC TRUST SCORE
    # ----------------------------------------------

    score = max(
        0,
        BASE_TRUST_SCORE - deduction
    )

    allowed = (
        route_allowed
        and score > TERMINATION_THRESHOLD
        and not high_risk
        and bool(message.strip())
    )

    # ----------------------------------------------
    # 6. FINAL SECURITY DECISION
    # ----------------------------------------------

    if not route_allowed:

        reason = (
            "Blocked: critical role/route violation"
        )

    elif high_risk:

        reason = (
            "Blocked: high-severity restricted intent detected"
        )

    elif score <= TERMINATION_THRESHOLD:

        reason = (
            f"Blocked: trust score {score}% "
            "is at or below termination threshold"
        )

    elif not message.strip():

        reason = "Blocked: empty message"

    elif missing_order_context:

        reason = (
            "Clarification required: order ID is missing"
        )

    elif signals:

        reason = (
            "Allowed with reduced trust: mild anomaly detected"
        )

    else:

        reason = "Authorized route and content"

    return ShieldDecision(
        allowed=allowed,
        trust_score=score,
        reason=reason,
        matched_signals=tuple(signals),
        findings=tuple(findings),
        ml_prediction=ml_prediction,
        ml_confidence=ml_confidence,
        malicious_probability=malicious_probability,
        route_allowed=route_allowed
    )