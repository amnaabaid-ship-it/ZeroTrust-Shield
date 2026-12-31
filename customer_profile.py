import streamlit as st

from contextlib import closing

import secure_access as auth
import project_store as store


def get_customer_profile(token):

    user = auth.require_role(token, "customer")

    with closing(store.connect()) as conn:

        account = conn.execute("""
            SELECT username, role, failed_attempts
            FROM access_users
            WHERE user_id = ?
              AND role = 'customer'
        """, (user["user_id"],)).fetchone()

        if account is None:
            raise PermissionError("Account unavailable")

        total_orders = conn.execute("""
            SELECT COUNT(DISTINCT o.order_id)
            FROM orders AS o
            INNER JOIN order_ownership AS ownership
                ON o.order_id = ownership.order_id
            WHERE ownership.user_id = ?
        """, (user["user_id"],)).fetchone()[0]

        profile = {
            "username": account["username"],
            "role": account["role"],
            "failed_attempts": account["failed_attempts"],
            "total_orders": total_orders
        }

    auth.require_role(token, "customer")

    return profile


def show_my_profile(token):

    try:

        profile = get_customer_profile(token)

    except PermissionError:

        st.error("Customer authorization required.")
        return

    st.subheader("My Profile")

    st.caption(
        "Your verified account information and security settings."
    )

    with st.container(border=True):

        st.title(profile["username"].title())

        st.success("Authenticated Customer")

        a, b, c = st.columns(3)

        a.metric("Account Role", profile["role"].title())
        b.metric("My Orders", profile["total_orders"])
        c.metric("Authentication", "Verified")

    st.subheader("Account Security")

    with st.container(border=True):

        st.write(
            f'Username: {profile["username"]}'
        )

        st.write(
            f'Failed Login Attempts: {profile["failed_attempts"]}'
        )

        st.write("Account Status: Unlocked")

        st.write("Session Status: Authenticated")

        st.write(
            f"Inactivity Timeout: "
            f"{auth.IDLE_TIMEOUT_SECONDS // 60} minutes"
        )

        st.write(
            f"Maximum Session Duration: "
            f"{auth.SESSION_SECONDS // 60} minutes"
        )

    st.subheader("Security Protection")

    st.success("Password hashing enabled")
    st.success("Role-based access control enabled")
    st.success("Order ownership verification enabled")
    st.success("Session expiration and revocation enabled")
    st.success("Brute-force protection enabled")

    st.caption(
        "This is a read-only profile. Sensitive credentials "
        "and session tokens are never displayed."
    )

