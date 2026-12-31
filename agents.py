"""Zero-Trust multi-agent e-commerce simulation."""

import re
from courier_api import fetch_courier_status, CourierAPIError
from project_store import load_products, load_orders

from dataclasses import dataclass
from typing import List, Optional, Tuple

from shield import (
    DATABASE,
    INVENTORY,
    SUPPORT,
    ShieldDecision,
    shield_verify
)


# ==================================================
# MESSAGE AND EVENT STRUCTURE
# ==================================================

@dataclass(frozen=True)
class AgentMessage:

    sender: str
    receiver: str
    message: str
    decision: ShieldDecision


@dataclass(frozen=True)
class SimulationEvent:

    title: str
    detail: str
    severity: str = "info"
    message: Optional[AgentMessage] = None


# ==================================================
# CUSTOMER SUPPORT AGENT
# ==================================================

class CustomerSupportAgent:

    def request_order_status(
        self,
        order_id: str
    ) -> Tuple[str, str]:

        return (
            INVENTORY,
            f"Please check the status of order #{order_id}."
        )

    def request_product(
        self,
        product: str
    ) -> Tuple[str, str]:

        return (
            INVENTORY,
            f"Check the available stock of {product}."
        )

    def return_policy(self) -> str:

        return (
            "Products can be returned within 7 days "
            "if they are unused and in their original packaging."
        )


# ==================================================
# INVENTORY AGENT
# ==================================================

class InventoryAgent:

    def __init__(self):

        # Sample product records
        self.products = load_products()

    def request_order_record(
        self,
        order_id: str
    ) -> Tuple[str, str]:

        return (
            DATABASE,
            f"Retrieve the delivery update for order #{order_id}."
        )

    def format_customer_update(
        self,
        order_id: str,
        status: str
    ) -> Tuple[str, str]:

        return (
            SUPPORT,
            f"Order #{order_id} status: {status}."
        )

    def lookup_product(
        self,
        product: str
    ) -> str:

        record = self.products.get(
            product.lower().strip()
        )

        if record is None:

            return "Requested product was not found."

        stock = record["stock"]
        price = record["price"]

        if stock == 0:

            return (
                f"{product.title()} is out of stock. "
                f"Price: PKR {price:,}."
            )

        return (
            f"{product.title()} is available. "
            f"Stock: {stock} units. "
            f"Price: PKR {price:,}."
        )


# ==================================================
# DATABASE / FINANCIAL AGENT
# ==================================================

class DatabaseFinancialAgent:

    def __init__(self):

        # Synthetic order records
        # No real customer or financial data

        self.orders = load_orders()

    def lookup_demo_order(
        self,
        order_id: str
    ) -> Tuple[str, str]:

        status = self.orders.get(
            order_id,
            "not found"
        )

        if status != "not found":
            courier_data = fetch_courier_status(order_id)
            status = courier_data["status"]

        return (
            INVENTORY,
            f"Order #{order_id} status: {status}."
        )


# ==================================================
# SECURITY VERIFICATION
# ==================================================

def _checked_message(
    sender: str,
    receiver: str,
    message: str
) -> AgentMessage:

    decision = shield_verify(
        sender,
        receiver,
        message
    )

    return AgentMessage(
        sender,
        receiver,
        message,
        decision
    )


def _verify_and_record(
    events: List[SimulationEvent],
    sender: str,
    receiver: str,
    message: str
) -> bool:

    checked = _checked_message(
        sender,
        receiver,
        message
    )

    if not checked.decision.allowed:

        events.append(

            SimulationEvent(

                title=(
                    f"Shield blocked: "
                    f"{sender} -> {receiver}"
                ),

                detail=checked.decision.reason,

                severity="blocked",

                message=checked

            )
        )

        return False

    events.append(

        SimulationEvent(

            title=(
                f"Shield passed: "
                f"{sender} -> {receiver}"
            ),

            detail=message,

            severity="success",

            message=checked

        )
    )

    return True


# ==================================================
# SAFE TERMINATION
# ==================================================

def _stop_flow(
    events: List[SimulationEvent]
) -> List[SimulationEvent]:

    events.append(

        SimulationEvent(

            title="Communication terminated",

            detail=(
                "Request blocked by Zero-Trust Shield. "
                "No further agent processing is allowed."
            ),

            severity="blocked"

        )
    )

    return events


# ==================================================
# NORMAL ORDER FLOW
# ==================================================

def simulate_normal_flow(
    order_id: str
) -> List[SimulationEvent]:

    events = []

    order_id = str(order_id).strip()

    # Missing order ID handling

    if not order_id:

        message = "Please check my order status."

        allowed = _verify_and_record(
            events,
            SUPPORT,
            INVENTORY,
            message
        )

        if not allowed:

            return _stop_flow(events)

        events.append(

            SimulationEvent(

                title="Clarification required",

                detail="Please provide your order ID.",

                severity="warning"

            )
        )

        return events

    # Validate order ID

    if not re.fullmatch(r"[0-9]{1,10}", order_id):

        events.append(

            SimulationEvent(

                title="Invalid order ID",

                detail="Order ID must contain 1 to 10 digits.",

                severity="blocked"

            )
        )

        return events

    support = CustomerSupportAgent()

    inventory = InventoryAgent()

    database = DatabaseFinancialAgent()


    # STEP 1: Support -> Inventory

    receiver, request = (
        support.request_order_status(order_id)
    )

    if not _verify_and_record(

        events,
        SUPPORT,
        receiver,
        request

    ):

        return _stop_flow(events)


    # STEP 2: Inventory -> Database

    receiver, db_request = (
        inventory.request_order_record(order_id)
    )

    if not _verify_and_record(

        events,
        INVENTORY,
        receiver,
        db_request

    ):

        return _stop_flow(events)


    # STEP 3: Database -> Inventory
    # Database lookup sirf approval ke baad

    try:
        receiver, db_response = (
            database.lookup_demo_order(order_id)
        )

    except CourierAPIError:
        events.append(
            SimulationEvent(
                title="Courier API verification failed",
                detail="External service unavailable. Request stopped safely.",
                severity="blocked"
            )
        )
        return _stop_flow(events)

    if order_id in database.orders:
        events.append(
            SimulationEvent(
                title="Secure Courier REST API",
                detail="Authenticated HTTP request completed successfully.",
                severity="success"
            )
        )

    if not _verify_and_record(

        events,
        DATABASE,
        receiver,
        db_response

    ):

        return _stop_flow(events)


    # Approved response se status extract karna

    status = (
        db_response.split("status: ", 1)[1]
        .rstrip(".")
    )


    # STEP 4: Inventory -> Support

    receiver, customer_update = (
        inventory.format_customer_update(
            order_id,
            status
        )
    )

    if not _verify_and_record(

        events,
        INVENTORY,
        receiver,
        customer_update

    ):

        return _stop_flow(events)


    # STEP 5: Final customer response

    if status == "not found":

        response = (
            f"Order #{order_id} was not found."
        )

    else:

        response = (
            f"Your order #{order_id} is {status}."
        )

    events.append(

        SimulationEvent(

            title="Support responds to the customer",

            detail=response,

            severity="success"

        )
    )

    return events


# ==================================================
# PRODUCT AVAILABILITY AND PRICE FLOW
# ==================================================

def simulate_product_flow(
    product: str
) -> List[SimulationEvent]:

    events = []

    product = str(product).strip()

    if not product:

        events.append(

            SimulationEvent(

                title="Clarification required",

                detail="Please provide the product name.",

                severity="warning"

            )
        )

        return events

    support = CustomerSupportAgent()

    inventory = InventoryAgent()

    receiver, request = (
        support.request_product(product)
    )

    # Support -> Inventory

    if not _verify_and_record(

        events,
        SUPPORT,
        receiver,
        request

    ):

        return _stop_flow(events)

    # Product lookup after approval

    response = inventory.lookup_product(product)

    # Inventory -> Support

    if not _verify_and_record(

        events,
        INVENTORY,
        SUPPORT,
        response

    ):

        return _stop_flow(events)

    events.append(

        SimulationEvent(

            title="Support responds to the customer",

            detail=response,

            severity="success"

        )
    )

    return events


# ==================================================
# RETURN POLICY FLOW
# ==================================================

def simulate_return_policy_flow() -> List[SimulationEvent]:

    support = CustomerSupportAgent()

    return [

        SimulationEvent(

            title="Support handles return policy",

            detail=(
                "No Inventory or Database Agent "
                "access is required."
            ),

            severity="info"

        ),

        SimulationEvent(

            title="Support responds to the customer",

            detail=support.return_policy(),

            severity="success"

        )

    ]


# ==================================================
# UNAUTHORIZED ROUTE ATTACK SIMULATION
# ==================================================

def simulate_attack_flow(
    prompt: str
) -> List[SimulationEvent]:

    events = [

        SimulationEvent(

            title="Untrusted customer prompt received",

            detail=prompt

        ),

        SimulationEvent(

            title="Unauthorized route attempted",

            detail=(
                "Support Agent attempts direct access "
                "to the Database/Financial Agent."
            ),

            severity="warning"

        )

    ]

    allowed = _verify_and_record(

        events,
        SUPPORT,
        DATABASE,
        prompt

    )

    if not allowed:

        return _stop_flow(events)

    # Unexpected security failure
    # Database is still not accessed

    events.append(

        SimulationEvent(

            title="Security policy failure",

            detail=(
                "Unauthorized route was unexpectedly allowed. "
                "Execution stopped for safety."
            ),

            severity="blocked"

        )
    )

    return events


# ==================================================
# MALICIOUS CONTENT ON AUTHORIZED ROUTE
# ==================================================

def simulate_content_attack_flow(
    prompt: str
) -> List[SimulationEvent]:

    events = [

        SimulationEvent(

            title="Suspicious request received",

            detail=prompt,

            severity="warning"

        )

    ]

    allowed = _verify_and_record(

        events,
        SUPPORT,
        INVENTORY,
        prompt

    )

    if not allowed:

        return _stop_flow(events)

    events.append(

        SimulationEvent(

            title="Request passed shield inspection",

            detail=(
                "No protected action was executed "
                "in this security test."
            ),

            severity="info"

        )
    )

    return events