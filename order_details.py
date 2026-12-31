from contextlib import closing

import secure_access as auth
import project_store as store


def get_customer_order_items(token, order_id):

    user = auth.require_role(token, "customer")

    with closing(store.connect()) as conn:

        conn.execute("BEGIN")

        ownership = conn.execute("""
            SELECT 1
            FROM orders AS o
            JOIN order_ownership AS ow
                ON o.order_id = ow.order_id
            WHERE o.order_id = ?
              AND ow.user_id = ?
        """, (
            str(order_id),
            user["user_id"]
        )).fetchone()

        if ownership is None:
            raise PermissionError(
                "Order unavailable or access denied."
            )

        rows = conn.execute("""
            SELECT
                p.name AS product_name,
                oi.quantity,
                oi.unit_price,
                oi.quantity * oi.unit_price AS subtotal
            FROM order_items AS oi
            JOIN products AS p
                ON oi.product_id = p.product_id
            WHERE oi.order_id = ?
              AND EXISTS (
                  SELECT 1
                  FROM order_ownership AS ow
                  WHERE ow.order_id = oi.order_id
                    AND ow.user_id = ?
              )
            ORDER BY oi.item_id
        """, (
            str(order_id),
            user["user_id"]
        )).fetchall()

        items = [dict(row) for row in rows]

    auth.require_role(token, "customer")

    return items


def show_order_details(token, order_id):

    import streamlit as st

    try:

        items = get_customer_order_items(
            token,
            order_id
        )

    except PermissionError:

        st.error("Order details unavailable or access denied.")
        return

    if not items:

        st.info("No item details available.")
        return

    st.divider()

    for item in items:

        left, right = st.columns([2, 1])

        with left:

            st.markdown(
                "**" + item["product_name"].title() + "**"
            )

            st.caption(
                f'Quantity: {item["quantity"]} | '
                f'Unit Price: PKR {item["unit_price"]:,}'
            )

        with right:

            st.metric(
                "Subtotal",
                f'PKR {item["subtotal"]:,}'
            )

    total = sum(
        item["subtotal"]
        for item in items
    )

    st.divider()

    st.metric(
        "Total Order Amount",
        f"PKR {total:,}"
    )

    st.caption(
        "Educational sample order details. "
        "No real payment transaction."
    )

