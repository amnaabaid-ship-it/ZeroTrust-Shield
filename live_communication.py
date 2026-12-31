
import streamlit as st
import secure_access as auth

from visual_theme import apply_visual_theme


def close_demo():

    token = st.session_state.pop(
        "demo_access_token", None
    )

    st.session_state.pop(
        "demo_admin_owner", None
    )

    if token:
        auth.logout(token)


def show_live_communication(admin_token, run_request):

    auth.require_role(admin_token, "admin")
    apply_visual_theme()

    owner = auth.hash_token(admin_token)

    if st.session_state.get("demo_admin_owner") != owner:
        close_demo()

    token = st.session_state.get("demo_access_token")

    user = auth.get_session(token, touch=False)

    if (
        not user
        or user["username"] != "customer1"
        or user["role"] != "customer"
    ):

        close_demo()

        try:
            token = auth.start_demo_session(
                admin_token, "customer1"
            )

        except PermissionError:
            st.error("Secure demo session unavailable.")
            return

        st.session_state["demo_access_token"] = token
        st.session_state["demo_admin_owner"] = owner

    def guarded_request(request_token, message):

        auth.require_role(admin_token, "admin")

        if request_token != token:
            raise PermissionError("Invalid demo session")

        auth.require_role(token, "customer")

        from orchestrator import sample_order_demo

        with sample_order_demo(admin_token):
            return run_request(token, message)

    from secure_workspace import show_secure_workspace

    st.caption("Security demonstration using sample order records.")

    show_secure_workspace(token, guarded_request)
