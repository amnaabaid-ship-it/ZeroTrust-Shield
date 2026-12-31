
import streamlit as st
from html import escape


def show_agent_network(trace):


    trace = [
        {
            **event,
            "receiver": "Request Rejected"
        }
        if str(event.get("receiver", "")) == "AI Security Screening"
        and str(event.get("decision", "")).upper() == "BLOCK"
        else event
        for event in (trace or [])
    ]

    if not trace:
        return

    html = ["""
    <style>

    .an-panel {
        background:#101B35;
        border:1px solid #344873;
        border-radius:12px;
        padding:15px;
    }

    .an-event {
        border-bottom:1px solid #344873;
        padding:12px 0;
    }

    .an-event:last-child {
        border-bottom:0;
    }

    .an-row {
        display:grid;
        grid-template-columns:25px minmax(0,1fr)
            35px minmax(0,1.1fr) 35px minmax(0,1fr);
        align-items:center;
        gap:9px;
    }

    .an-index {
        color:#B0AEF5;
        font-size:11px;
        font-weight:800;
    }

    .an-node {
        background:#162544;
        border:1px solid #344873;
        border-radius:8px;
        padding:13px 8px;
        text-align:center;
        color:#F5F7FF;
        font-size:12px;
        overflow-wrap:anywhere;
    }

    .an-node-label {
        color:#B8C6DF;
        font-size:9px;
        letter-spacing:1px;
        margin-bottom:5px;
    }

    .an-shield {
        background:#080D20;
        border:1px solid var(--accent);
        border-radius:9px;
        padding:9px;
        text-align:center;
    }

    .an-shield-icon {
        width:28px;
        height:33px;
        margin:0 auto 4px;
        background:var(--accent);
        color:#080D20;
        clip-path:polygon(
            50% 0%,98% 20%,88% 70%,
            50% 100%,12% 70%,2% 20%
        );
        display:grid;
        place-items:center;
        font-weight:900;
        font-size:17px;
    }

    .an-shield-name {
        color:var(--accent);
        font-size:11px;
        font-weight:800;
    }

    .an-score {
        color:#F5F7FF;
        font-size:11px;
        margin-top:4px;
    }

    .an-arrow {
        color:var(--accent);
        text-align:center;
        font-size:22px;
    }

    .an-reason {
        color:#B8C6DF;
        font-size:11px;
        margin:8px 0 0 34px;
        overflow-wrap:anywhere;
    }

    .an-decision {
        color:var(--accent);
        font-weight:800;
        margin-top:4px;
        font-size:10px;
    }

    @media(max-width:700px) {

        .an-row {
            grid-template-columns:18px minmax(0,1fr)
                15px minmax(0,1fr) 15px minmax(0,1fr);
            gap:4px;
        }

        .an-node {
            padding:8px 4px;
            font-size:10px;
        }

        .an-shield-name {
            font-size:9px;
        }

        .an-arrow {
            font-size:15px;
        }
    }

    </style>

    <div class="an-panel">
    """]

    for index, entry in enumerate(trace, 1):

        sender = escape(str(
            entry.get("sender", "Unknown")
        ))

        receiver_raw = str(
            entry.get("receiver", "Unknown")
        )

        receiver = escape(receiver_raw)

        decision = str(
            entry.get("decision", "UNKNOWN")
        )

        score = escape(str(
            entry.get("trust_score", "Not reported")
        ))

        reason = escape(str(
            entry.get("reason", "Not reported")
        ))

        color = (
            "#A8F5D8" if decision == "ALLOW"
            else "#FF718B" if decision == "BLOCK"
            else "#F4C978"
        )

        is_http = "HTTP Service" in receiver_raw

        shield_name = (
            "Secure HTTP Gateway"
            if is_http else "Zero Trust Shield"
        )

        symbol = (
            "&#10003;" if decision == "ALLOW"
            else "&#10005;" if decision == "BLOCK"
            else "?"
        )

        outgoing = (
            "&#8594;" if decision == "ALLOW"
            else "&#10005;" if decision == "BLOCK"
            else "&#8212;"
        )

        receiver_status = (
            "RECEIVER - ALLOWED"
            if decision == "ALLOW"
            else "RECEIVER - BLOCKED"
            if decision == "BLOCK"
            else "RECEIVER"
        )

        html.append(f"""

        <div class="an-event" style="--accent:{color}">

            <div class="an-row">

                <div class="an-index">
                    {index:02d}
                </div>

                <div class="an-node">

                    <div class="an-node-label">
                        SENDER
                    </div>

                    {sender}

                </div>

                <div class="an-arrow">
                    &#8594;
                </div>

                <div class="an-shield">

                    <div class="an-shield-icon">
                        {symbol}
                    </div>

                    <div class="an-shield-name">
                        {shield_name}
                    </div>

                    <div class="an-score">
                        Trust: {score}
                    </div>

                    <div class="an-decision">
                        {escape(decision)}
                    </div>

                </div>

                <div class="an-arrow">
                    {outgoing}
                </div>

                <div class="an-node">

                    <div class="an-node-label">
                        {receiver_status}
                    </div>

                    {receiver}

                </div>

            </div>

            <div class="an-reason">
                <strong>Verification:</strong>
                {reason}
            </div>

        </div>

        """)

    html.append("</div>")

    st.html("".join(html))

    st.caption(
        "Recorded security verification events."
    )
