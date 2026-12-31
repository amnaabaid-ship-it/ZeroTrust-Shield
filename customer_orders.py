import streamlit as st
import pandas as pd

from contextlib import closing

import secure_access as auth
import project_store as store


def get_customer_orders(token):

    user = auth.require_role(token, "customer")

    with closing(store.connect()) as conn:

        rows = conn.execute("""
            SELECT DISTINCT
                o.order_id,
                o.status
            FROM orders AS o
            INNER JOIN order_ownership AS ownership
                ON o.order_id = ownership.order_id
            WHERE ownership.user_id = ?
            ORDER BY o.order_id
        """, (user["user_id"],)).fetchall()

        orders = [dict(row) for row in rows]

    auth.require_role(token, "customer")

    return orders


def show_my_orders(token):

    try:

        orders = get_customer_orders(token)

    except PermissionError:

        st.error("Customer authorization required.")
        return

    st.subheader("My Orders")

    st.caption(
        "View your orders through verified ownership access."
    )

    delivered = sum(
        str(o["status"]).lower() == "delivered"
        for o in orders
    )

    cancelled = sum(
        str(o["status"]).lower() == "cancelled"
        for o in orders
    )

    a, b, c = st.columns(3)

    a.metric("My Orders", len(orders))
    b.metric("Delivered", delivered)
    c.metric("Cancelled", cancelled)

    st.button(
        "Refresh My Orders",
        key="refresh_my_orders"
    )

    if not orders:

        st.info("No orders associated with your account.")
        return

    statuses = sorted({
        str(o["status"]).title()
        for o in orders
    })

    selected = st.selectbox(
        "Filter by Order Status",
        ["All Orders"] + statuses,
        key="my_orders_filter"
    )

    for order in orders:

        status = str(order["status"]).title()

        if selected != "All Orders" and status != selected:
            continue

        with st.container(border=True):

            left, right = st.columns([2, 1])

            left.subheader(
                f'Order #{order["order_id"]}'
            )

            left.caption("Ownership verified")

            if status == "Delivered":

                right.success(status.upper())

            elif status == "Cancelled":

                right.error(status.upper())

            elif status == "Shipped":

                right.info(status.upper())

            else:

                right.warning(status.upper())

            from order_details import show_order_details

            show_order_details(
                token,
                order["order_id"]
            )

    st.caption(
        "Only orders belonging to the authenticated customer "
        "are retrieved from the database."
    )

    st.caption(
        "Displayed statuses are stored database records. "
        "Use the AI Security Console for courier tracking."
    )

