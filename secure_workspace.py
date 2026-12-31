
import hashlib
import time
import math
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from html import escape

import secure_access as auth
import shield

from identity_ui import header, LIME, VIOLET, RED, GOLD
from agent_network import show_agent_network


CSS = '''
<style>
.ai-message {
    padding:17px;
    border:1px solid #344873;
    border-radius:12px;
    background:#162544;
    margin-bottom:12px;
}
.ai-user {
    background:#B0AEF512;
    border-color:#B0AEF535;
    margin-left:30px;
}
.ai-assistant {
    margin-right:25px;
    border-left:3px solid var(--accent);
}
.ai-label {
    font-size:10px;
    letter-spacing:1.6px;
    font-weight:800;
    color:var(--accent);
    margin-bottom:8px;
}
.ai-content {
    font-size:14px;
    color:#F5F7FF;
    line-height:1.7;
    white-space:pre-wrap;
    overflow-wrap:anywhere;
}
.ai-card {
    background:linear-gradient(145deg,#162544,#101B35);
    border:1px solid #344873;
    border-radius:10px;
    padding:14px;
    margin-bottom:10px;
}
.ai-caption {
    color:#B8C6DF;
    font-size:11px;
}
.ai-value {
    font-size:23px;
    font-weight:800;
    color:var(--accent);
    margin-top:6px;
    overflow-wrap:anywhere;
}
.ai-status {
    padding:12px;
    border-radius:8px;
    border:1px solid #A8F5D835;
    background:#A8F5D80B;
    color:#A8F5D8;
    font-size:12px;
    font-weight:700;
}
.ai-controls {
    display:grid;
    grid-template-columns:repeat(2,minmax(0,1fr));
    gap:8px;
}
.ai-control {
    padding:10px;
    background:#162544;
    border:1px solid #344873;
    border-radius:7px;
    font-size:11px;
    color:#B0AEF5;
}
</style>
'''


def safe(value):
    return escape(str(value))


def numeric(value):
    try:
        value = float(value)
        return value if math.isfinite(value) else None
    except (ValueError,TypeError):
        return None


def percentage(value):
    value = numeric(value)
    return f"{value:.2f}%" if value is not None else "Not reported"


def color_for(decision):
    return LIME if decision=="ALLOW" else RED if decision=="BLOCK" else GOLD


def card(label,value,color=VIOLET):
    st.html(f'''
    <div class="ai-card" style="--accent:{color}">
        <div class="ai-caption">{safe(label)}</div>
        <div class="ai-value">{safe(value)}</div>
    </div>
    ''')


def bubble(label,message,color,user=False):

    style = "ai-user" if user else "ai-assistant"

    st.html(f'''
    <div class="ai-message {style}" style="--accent:{color}">
        <div class="ai-label">{safe(label)}</div>
        <div class="ai-content">{safe(message)}</div>
    </div>
    ''')


def show_gauge(score):

    score = numeric(score)

    if score is None or not 0 <= score <= 100:
        st.caption("Trust score not available.")
        return

    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score,
        number={"font":{"size":40}},
        title={"text":"Dynamic Trust Score","font":{"size":14}},
        gauge={
            "axis":{"range":[0,100]},
            "bar":{"color":RED if score<=60 else LIME},
            "steps":[
                {"range":[0,60],"color":"#492C37"},
                {"range":[60,100],"color":"#243B72"}
            ],
            "borderwidth":0
        }
    ))

    fig.update_layout(
        height=200,
        paper_bgcolor="rgba(0,0,0,0)",
        font_color="#F5F7FF",
        margin=dict(l=20,r=20,t=40,b=10)
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={"displayModeBar":False}
    )




def show_secure_workspace(token, run_request):

    auth.require_role(token, "customer")

    from visual_theme import apply_visual_theme
    apply_visual_theme()

    owner = hashlib.sha256(token.encode()).hexdigest()

    if st.session_state.get("ai_workspace_owner") != owner:
        st.session_state.pop("pending_order_id", None)
        st.session_state["ai_workspace_owner"] = owner
        st.session_state.request_result = None

    st.html("""
    <style>
    .net-header {
        display:flex;
        align-items:center;
        gap:14px;
        padding:12px 0;
    }
    .net-heading {
        font-size:29px;
        font-weight:800;
        color:#F5F7FF;
    }
    .net-caption {
        color:#B8C6DF;
        font-size:12px;
    }
    .net-panel {
        background:linear-gradient(
            130deg,#162544,#101B35
        );
        border:1px solid #344873;
        border-radius:12px;
        padding:18px;
    }
    .net-flow {
        display:flex;
        align-items:center;
        justify-content:center;
        gap:12px;
        margin:18px 0 10px;
    }
    .net-agent {
        flex:1;
        background:#080D20;
        border:1px solid #344873;
        border-radius:10px;
        text-align:center;
        padding:18px 8px;
        font-size:13px;
        color:#F5F7FF;
        font-weight:650;
    }
    .net-icon {
        font-size:25px;
        color:#B0AEF5;
        margin-bottom:9px;
    }
    .net-shield {
        color:#A8F5D8;
        text-align:center;
        font-size:10px;
    }
    .net-arrow {
        font-size:23px;
        color:#B0AEF5;
    }
    .net-value {
        font-size:25px;
        font-weight:800;
        color:#B0AEF5;
        padding-top:5px;
    }
    .net-badge {
        border:1px solid #344873;
        border-radius:8px;
        padding:10px 12px;
        background:#162544;
        color:#B8C6DF;
        margin-bottom:12px;
    }
    @media(max-width:700px) {
        .net-flow { flex-wrap:wrap; }
        .net-agent { min-width:90px; }
    }
    </style>

    <div class="net-header">
        <div>
            <div class="net-heading">
                Live Agent Communication
            </div>
            <div class="net-caption">
                Secure message execution and verification
            </div>
        </div>
    </div>
    """)

    network = st.container()

    left, right = st.columns([1.25, 1])

    with left:

        with st.form(
            "communication_terminal",
            clear_on_submit=True
        ):

            st.markdown("**Request Terminal**")

            message = st.text_area(
                "Request",
                placeholder="Enter your request...",
                height=95,
                max_chars=2000,
                label_visibility="collapsed"
            )

            a, b = st.columns([3, 1])

            execute = a.form_submit_button(
                "Execute Request",
                type="primary",
                use_container_width=True
            )

            clear = b.form_submit_button(
                "Clear",
                use_container_width=True
            )

        if clear:
            st.session_state.pop("pending_order_id", None)

        if execute or clear:
            st.session_state.request_result = None

        if execute:

            started = time.perf_counter()

            try:
                with st.spinner("Executing secure workflow..."):
                    # ORDER_CONTEXT_FIX
                    import re

                    pending = st.session_state.pop(
                        "pending_order_id", False
                    )

                    original_message = message.strip()

                    order_number = re.fullmatch(
                        r"#?([0-9]{1,10})",
                        original_message
                    )

                    if pending and order_number:
                        message = (
                            "Where is my order #"
                            + order_number.group(1)
                            + "?"
                        )

                    response = run_request(token, message)
                    auth.require_role(token, "customer")

                st.session_state.request_result = response

                missing_order = (
                    re.search(
                        r"\b(order|parcel|shipment)\b",
                        message,
                        re.I
                    )
                    and re.search(
                        r"\b(where|track|status|delivery|arrive|shipped)\b",
                        message,
                        re.I
                    )
                    and not re.search(r"[0-9]", message)
                )

                if (
                    response.get("decision") == "CLARIFICATION"
                    and response.get("response_guard_status") == "PASS"
                    and missing_order
                ):
                    st.session_state["pending_order_id"] = True
                st.session_state["ai_elapsed"] = (
                    time.perf_counter() - started
                )

            except Exception:
                st.error("Request processing failed safely.")

    result = st.session_state.get("request_result")

    with network:

        if result and result.get("trace"):

            st.markdown("**Agent Network - Execution Trace**")

            show_agent_network(result["trace"])

        else:

            st.html("""
            <div class="net-panel">

                <strong>Agent Network</strong>

                <div class="net-flow">

                    <div class="net-agent">
                        <div class="net-icon">&#9672;</div>
                        Support Agent
                    </div>

                    <div class="net-shield">
                        SHIELD
                        <div class="net-arrow">&#10231;</div>
                    </div>

                    <div class="net-agent">
                        <div class="net-icon">&#9638;</div>
                        Inventory Agent
                    </div>

                    <div class="net-shield">
                        SHIELD
                        <div class="net-arrow">&#10231;</div>
                    </div>

                    <div class="net-agent">
                        <div class="net-icon">&#9741;</div>
                        Database Agent
                    </div>

                </div>

                <div class="net-caption">
                    Configured architecture -
                    no execution trace available.
                </div>

            </div>
            """)

    with right:

        with st.container(border=True):

            st.markdown("**Security Inspector**")

            decision = (
                result.get("decision", "UNKNOWN")
                if result else "PENDING"
            )

            score = numeric(
                result.get("trust_score")
            ) if result else None

            risk = percentage(
                result.get("risk_probability")
            ) if result else "-"

            color = (
                color_for(decision)
                if result else VIOLET
            )

            st.html(f"""
            <div class="net-badge">
                Message Security:
                <strong style="color:{color_for(result.get('message_security', 'UNKNOWN')) if result else VIOLET}">
                    {safe(result.get("message_security", "NOT EVALUATED") if result else "PENDING")}
                </strong>
            </div>

            <div class="net-badge">
                Workflow Decision:
                <strong style="color:{color}">
                    {safe(decision)}
                </strong>
            </div>

            <div style="display:flex;gap:25px">
                <div style="flex:1">
                    <div class="net-caption">
                        Trust Score
                    </div>
                    <div class="net-value">
                        {f"{score:g}/100" if score is not None else "-"}
                    </div>
                </div>

            </div>
            """)

            if result:

                st.caption(
                    "Response Guard: " +
                    str(result.get(
                        "response_guard_status",
                        "Not reported"
                    ))
                )

    with st.container(border=True):

        st.markdown("**Execution Result**")

        if result is None:
            st.caption("Awaiting request.")

        elif result.get("decision") == "ALLOW":
            st.success(str(result.get("response", "")))

        elif result.get("decision") == "BLOCK":

            if result.get("order_access") == "DENIED":
                st.info(
                    "Order not available for your account. "
                    "Please check your order number."
                )
            else:
                st.error("Request blocked by the security system.")

        else:
            reply = result.get("response")

            if (
                result.get("response_guard_status") == "PASS"
                and isinstance(reply, str)
                and reply.strip()
            ):
                st.info(reply)

            if st.session_state.get("pending_order_id"):
                st.warning(
                    "Please enter your order number "
                    "to continue."
                )
            elif not reply:
                st.info("Please clarify your request.")



