import sqlite3
import pandas as pd
import streamlit as st
import plotly.express as px

from pathlib import Path
from contextlib import closing

import secure_access as auth

LIME = "#A8F5D8"
VIOLET = "#B0AEF5"
RED = "#FF718B"
GOLD = "#F4C978"


def load_events(token):

    auth.require_role(token, "admin")

    path = Path("data/zero_trust.sqlite3").resolve()

    with closing(sqlite3.connect(
        path.as_uri() + "?mode=ro", uri=True
    )) as conn:

        available = {
            row[1] for row in
            conn.execute("PRAGMA table_info(audit_logs)")
        }

        permitted = [
            "timestamp", "created_at", "event_time",
            "request_id", "sender", "receiver",
            "decision", "trust_score", "reason"
        ]

        columns = [
            c for c in permitted if c in available
        ]

        fields = ", ".join(f'"{c}"' for c in columns)

        df = pd.read_sql_query(
            f"SELECT rowid AS event_id, {fields} "
            "FROM audit_logs ORDER BY rowid DESC",
            conn
        )

    auth.require_role(token, "admin")

    return df


def show_audit_center(token, safe_csv):

    auth.require_role(token, "admin")

    from visual_theme import apply_visual_theme
    apply_visual_theme()

    st.html("""
    <style>
    .ac-head {
        padding:18px 22px;
        border:1px solid #344873;
        border-radius:12px;
        background:linear-gradient(
            110deg,#203359,#101B35
        );
    }

    .ac-eyebrow {
        color:#B0AEF5;
        font-size:10px;
        font-weight:800;
        letter-spacing:2px;
    }

    .ac-title {
        color:#F5F7FF;
        font-size:28px;
        font-weight:800;
        letter-spacing:-1px;
        margin:5px 0;
    }

    .ac-caption {
        color:#B8C6DF;
        font-size:12px;
    }

    .ac-grid {
        display:grid;
        grid-template-columns:repeat(4,minmax(0,1fr));
        gap:12px;
    }

    .ac-card {
        background:linear-gradient(
            145deg,#162544,#101B35
        );
        border:1px solid #344873;
        border-top:2px solid var(--accent);
        border-radius:10px;
        padding:15px;
    }

    .ac-value {
        color:var(--accent);
        font-size:28px;
        font-weight:800;
        margin-top:7px;
    }

    .ac-panel {
        background:#162544;
        border:1px solid #344873;
        border-radius:12px;
        padding:17px;
    }

    .ac-track {
        height:13px;
        display:flex;
        overflow:hidden;
        border-radius:7px;
        background:#203359;
        margin:16px 0;
    }

    .ac-legend {
        display:flex;
        justify-content:space-between;
        gap:10px;
        font-size:12px;
        flex-wrap:wrap;
    }

    @media(max-width:750px) {
        .ac-grid {
            grid-template-columns:repeat(2,minmax(0,1fr));
        }
    }
    </style>

    <div class="ac-head">
        <div class="ac-eyebrow">
            ZERO TRUST / EVENT INTELLIGENCE
        </div>
        <div class="ac-title">Security Audit Center</div>
        <div class="ac-caption">
            Security event investigation
            and audit evidence
        </div>
    </div>
    """)

    st.button(
        "Refresh Audit Records",
        icon=":material/refresh:",
        key="ac_refresh"
    )

    df = load_events(token)

    if df.empty:
        st.info("No audit records available.")
        return

    decisions = (
        df["decision"].fillna("UNKNOWN")
        .astype(str).str.strip().str.upper()
    )

    total = len(df)
    allowed = int(decisions.isin(["ALLOW","ALLOWED"]).sum())
    blocked = int(decisions.isin(["BLOCK","BLOCKED"]).sum())
    other = total - allowed - blocked

    st.subheader("Security Event Explorer")

    a,b,c = st.columns([1,1.5,1.5])

    decision_filter = a.selectbox(
        "Access Decision",
        ["ALL"] + sorted(decisions.unique().tolist()),
        key="ac_decision"
    )

    request_filter = b.text_input(
        "Request ID",
        placeholder="Search request ID",
        key="ac_request"
    )

    route_filter = c.text_input(
        "Agent or Security Layer",
        placeholder="Search sender or receiver",
        key="ac_route"
    )

    filtered = df.copy()

    if decision_filter != "ALL":
        filtered = filtered[
            decisions.loc[filtered.index] == decision_filter
        ]

    if request_filter and "request_id" in filtered.columns:

        filtered = filtered[
            filtered.request_id.astype(str).str.contains(
                request_filter,
                case=False,
                regex=False
            )
        ]

    if route_filter:

        mask = pd.Series(False,index=filtered.index)

        for col in ["sender","receiver"]:

            if col in filtered.columns:

                mask |= filtered[col].astype(str).str.contains(
                    route_filter,
                    case=False,
                    regex=False
                )

        filtered = filtered[mask]

    st.caption(
        f"Showing {len(filtered):,} of {total:,} recorded events"
    )

    if filtered.empty:
        st.warning("No matching security events.")
        return

    st.dataframe(
        filtered,
        hide_index=True,
        height=370,
        use_container_width=True,
        column_config={
            "event_id":"Event ID",
            "created_at":"Date & Time",
            "request_id":"Request ID",
            "sender":"Source",
            "receiver":"Destination",
            "decision":"Decision",
            "trust_score":st.column_config.ProgressColumn(
                "Trust Score",
                min_value=0,
                max_value=100,
                format="%.0f"
            ),
            "reason":"Security Reason"
        }
    )

    st.subheader("Event Investigation")

    event_id = st.selectbox(
        "Inspect Recorded Event",
        filtered.event_id.tolist(),
        format_func=lambda x: f"Event #{x}",
        key="ac_inspect"
    )

    event = filtered[
        filtered.event_id == event_id
    ].iloc[0]

    status = str(event.get("decision","UNKNOWN")).upper()


    with st.container(border=True):

        from html import escape

        color = (
            LIME if status in ["ALLOW","ALLOWED"]
            else RED if status in ["BLOCK","BLOCKED"]
            else GOLD
        )

        score = pd.to_numeric(
            event.get("trust_score"),
            errors="coerce"
        )

        trust = (
            f"{score:.0f}/100"
            if pd.notna(score)
            else "Not recorded"
        )

        source = escape(
            str(event.get("sender","Not recorded"))
        )

        destination = escape(
            str(event.get("receiver","Not recorded"))
        )

        reason = escape(
            str(event.get("reason","Not recorded"))
        )

        st.html(f"""
        <div style="padding:6px">

            <div style="display:flex;
                        justify-content:space-between;
                        align-items:center;
                        flex-wrap:wrap;
                        gap:10px">

                <strong>Event #{escape(str(event_id))}</strong>

                <strong style="color:{color}">
                    {escape(status)}
                </strong>

                <span>Trust Score: {trust}</span>

            </div>

            <div style="background:#162544;
                        border:1px solid #344873;
                        border-radius:8px;
                        padding:12px;
                        margin:12px 0;
                        text-align:center;
                        overflow-wrap:anywhere">

                {source}
                <span style="color:{LIME}">
                    &nbsp; &rarr; &nbsp;
                </span>
                {destination}

            </div>

            <div style="color:#B8C6DF;font-size:12px">
                Security Reason
            </div>

            <div style="margin-top:5px;
                        overflow-wrap:anywhere">
                {reason}
            </div>

        </div>
        """)

    auth.require_role(token,"admin")

    st.download_button(
        "Export Security Evidence",
        data=safe_csv(filtered),
        file_name="security_audit_logs.csv",
        mime="text/csv",
        icon=":material/download:",
        key="ac_export"
    )

    st.caption(
        "Read-only audit investigation. "
        "Original security records remain unchanged."
    )

