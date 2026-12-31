import sqlite3
from pathlib import Path
from datetime import datetime
from contextlib import closing
from html import escape

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import secure_access as auth
import shield

from health_monitor import check_all_services


CSS = """
<style>
.stApp {
    background: #0D0E11 !important;
}

.stApp .block-container {
    max-width: 1800px !important;
    padding: 2.8rem 1.6rem 1.5rem !important;
}















.soc-header {
    position: relative;
    overflow: hidden;
    padding: 22px 26px;
    border: 1px solid #353941;
    border-radius: 15px;
    background:
        radial-gradient(ellipse at 85% 50%,#B9EE4218,transparent 38%),
        linear-gradient(110deg,#1B1E25,#080D20);
}

.soc-eyebrow {
    font-size: 10px;
    font-weight: 750;
    letter-spacing: 3px;
    color: #A8F5D8;
    margin-bottom: 8px;
}

.soc-title {
    font-size: clamp(24px,3vw,36px);
    font-weight: 750;
    letter-spacing: -1.5px;
    color: #F6F7F9;
    line-height: 1.15;
}

.soc-subtitle {
    font-size: 13px;
    color: #B8C6DF;
    margin-top: 10px;
    max-width: 75%;
}

.soc-radar {
    position: absolute;
    width: 180px;
    height: 180px;
    right: 32px;
    top: -20px;
    border-radius: 50%;
    background:
        repeating-radial-gradient(
            circle,transparent 0 21px,
            #A8F5D826 22px 23px
        );
    opacity: .65;
    pointer-events: none;
}

.soc-radar::before {
    content: "";
    position: absolute;
    inset: 0;
    border-radius: 50%;
    background: conic-gradient(
        transparent 65%,#A8F5D870 99%,transparent
    );
    animation: soc-scan 7s linear infinite;
}

@keyframes soc-scan {
    to {transform:rotate(360deg)}
}

@media(prefers-reduced-motion:reduce) {
    .soc-radar::before {animation:none}
}

.soc-kpis {
    display:grid;
    grid-template-columns:repeat(4,minmax(0,1fr));
    gap:14px;
    margin: 4px 0;
}

.soc-kpi {
    position:relative;
    overflow:hidden;
    padding:17px;
    min-height:116px;
    border:1px solid #30333D;
    border-radius:12px;
    background:linear-gradient(135deg,#162544,#15161B);
    transition:transform .18s ease,border-color .18s ease;
}

.soc-kpi:hover {
    transform:translateY(-3px);
    border-color:var(--accent);
}

.soc-kpi::after {
    content:"";
    position:absolute;
    width:105px;
    height:105px;
    right:-40px;
    bottom:-40px;
    border-radius:50%;
    border:15px solid var(--accent);
    opacity:.06;
}

.soc-kpi-icon {
    color:var(--accent);
    font-size:23px;
    font-weight:700;
}

.soc-kpi-label {
    color:#A7ADBA;
    font-size:12px;
    margin-top:7px;
}

.soc-kpi-value {
    color:#F5F7FF;
    font-size:29px;
    font-weight:750;
    letter-spacing:-1px;
}

.soc-kpi-note {
    font-size:11px;
    color:var(--accent);
}

.soc-panel-title {
    font-size:17px;
    font-weight:700;
    color:#F5F7FF;
    margin-bottom:3px;
}

.soc-panel-sub {
    font-size:12px;
    color:#969DAC;
    margin-bottom:10px;
}

.soc-row {
    display:flex;
    align-items:center;
    justify-content:space-between;
    gap:10px;
    padding:10px 0;
    border-bottom:1px solid #2C2F38;
    font-size:12px;
    color:#C6CBD4;
}

.soc-row strong {
    color:#F5F7FF;
    text-align:right;
    overflow-wrap:anywhere;
}

.soc-pill {
    padding:5px 9px;
    border-radius:5px;
    font-size:10px;
    font-weight:750;
    white-space:nowrap;
}

.soc-event {
    display:grid;
    grid-template-columns:55px minmax(0,1fr) auto;
    align-items:center;
    gap:10px;
    border-bottom:1px solid #2B2D35;
    padding:11px 0;
    font-size:12px;
}

.soc-event small {
    color:#818999;
}

.stApp [data-testid="stVerticalBlockBorderWrapper"] {
    background:#17181E !important;
    border:1px solid #30333B !important;
    border-radius:13px !important;
}

@media(max-width:850px) {
    .soc-kpis {grid-template-columns:repeat(2,minmax(0,1fr))}
    .soc-radar {display:none}
    .soc-subtitle {max-width:100%}
}

</style>
"""


def safe(value):
    return escape(str(value))


def pill(text, color):
    return (
        f'<span class="soc-pill" style="color:{color};'
        f'background:{color}18">{safe(text)}</span>'
    )


def title(name, subtitle):
    st.html(
        f'<div class="soc-panel-title">{safe(name)}</div>'
        f'<div class="soc-panel-sub">{safe(subtitle)}</div>'
    )


def row(label, value):
    return (
        f'<div class="soc-row"><span>{safe(label)}</span>'
        f'<strong>{safe(value)}</strong></div>'
    )


def kpi(icon, label, value, note, color):
    return f"""
    <div class="soc-kpi" style="--accent:{color}">
        <div class="soc-kpi-icon">{icon}</div>
        <div class="soc-kpi-label">{safe(label)}</div>
        <div class="soc-kpi-value">{safe(value)}</div>
        <div class="soc-kpi-note">{safe(note)}</div>
    </div>
    """


def get_snapshot(token):
    auth.require_role(token, "admin")

    path = Path("data/zero_trust.sqlite3").resolve()

    with closing(sqlite3.connect(
        path.as_uri()+"?mode=ro", uri=True
    )) as c:

        counts = dict(c.execute("""
            SELECT UPPER(TRIM(COALESCE(decision,''))), COUNT(*)
            FROM audit_logs GROUP BY 1
        """).fetchall())

        total = sum(counts.values())

        allowed = (
            counts.get("ALLOW",0) +
            counts.get("ALLOWED",0)
        )

        blocked = (
            counts.get("BLOCK",0) +
            counts.get("BLOCKED",0)
        )

        cols = {
            x[1] for x in
            c.execute("PRAGMA table_info(audit_logs)")
        }

        sender = "sender" if "sender" in cols else "''"
        receiver = "receiver" if "receiver" in cols else "''"

        events = c.execute(f"""
            SELECT rowid,{sender},{receiver},decision
            FROM audit_logs
            ORDER BY rowid DESC LIMIT 6
        """).fetchall()

    auth.require_role(token, "admin")

    return total, allowed, blocked, events



COMPACT_CSS = """
<style>
.stApp .block-container {
    padding:2rem 1.25rem 1rem !important;
    max-width:1800px !important;
}

.cc {
    color:#F0F2F5;
    font-family:inherit;
}

.cc-head {
    position:relative;
    overflow:hidden;
    border:1px solid #343740;
    border-radius:12px;
    padding:12px 18px;
    background:
        radial-gradient(ellipse at 95% 50%,#A7DF3320,transparent 40%),
        linear-gradient(115deg,#24232E,#17191D);
    margin-bottom:12px;
}

.cc-label {
    color:#A8F5D8;
    font-size:10px;
    font-weight:750;
    letter-spacing:2.5px;
}

.cc-heading {
    font-size:28px;
    font-weight:800;
    letter-spacing:-1.2px;
    margin:5px 0;
}

.cc-caption {
    color:#989EAD;
    font-size:12px;
}

.cc-grid {
    display:grid;
    gap:12px;
    margin-bottom:12px;
}

.cc-four {
    grid-template-columns:repeat(4,minmax(0,1fr));
}

.cc-three {
    grid-template-columns:repeat(3,minmax(0,1fr));
}

.cc-two {
    grid-template-columns:repeat(2,minmax(0,1fr));
}

.cc-card {
    min-width:0;
    background:linear-gradient(145deg,#1D1F26,#17191E);
    border:1px solid #30343D;
    border-radius:12px;
    padding:14px;
    transition:border-color .2s,transform .2s;
}

.cc-card:hover {
    border-color:#626D4B;
}

.cc-stat {
    position:relative;
    overflow:hidden;
    border-top:2px solid var(--accent);
}

.cc-stat-icon {
    display:inline-grid;
    place-items:center;
    width:29px;
    height:29px;
    color:var(--accent);
    background:color-mix(in srgb,var(--accent) 12%,transparent);
    border-radius:7px;
    font-size:17px;
    margin-bottom:6px;
}

.cc-stat-value {
    font-size:26px;
    font-weight:800;
    letter-spacing:-1px;
    margin:3px 0;
}

.cc-title {
    font-size:15px;
    font-weight:750;
    margin-bottom:3px;
}

.cc-ring {
    width:126px;
    aspect-ratio:1;
    border-radius:50%;
    margin:15px auto;
    display:grid;
    place-items:center;
}

.cc-ring-inner {
    width:101px;
    aspect-ratio:1;
    border-radius:50%;
    background:#101B35;
    display:grid;
    place-content:center;
    text-align:center;
}

.cc-ring-inner strong {
    font-size:23px;
    letter-spacing:-1px;
}

.cc-ring-inner small {
    color:#B8C6DF;
    font-size:9px;
    letter-spacing:1px;
}

.cc-row {
    display:flex;
    justify-content:space-between;
    align-items:center;
    gap:8px;
    padding:8px 0;
    border-bottom:1px solid #30333C;
    color:#C5C9D2;
    font-size:11px;
}

.cc-row strong {
    color:#F5F7FF;
    text-align:right;
}

.cc-bar-track {
    height:7px;
    border-radius:4px;
    background:#30333D;
    overflow:hidden;
    margin:5px 0 9px;
}

.cc-bar {
    height:100%;
    border-radius:4px;
    background:linear-gradient(90deg,#7162BE,#B9A7FF);
}

.cc-records {
    font-size:29px;
    font-weight:800;
    color:#A8F5D8;
    letter-spacing:-1px;
    margin-top:17px;
}

.cc-tag {
    display:inline-block;
    padding:4px 7px;
    border-radius:5px;
    color:var(--tag);
    background:color-mix(in srgb,var(--tag) 10%,transparent);
    font-size:10px;
    font-weight:750;
    white-space:nowrap;
}

.cc-event {
    display:grid;
    grid-template-columns:45px minmax(0,1fr) auto;
    align-items:center;
    gap:8px;
    font-size:11px;
    padding:9px 0;
    border-bottom:1px solid #30333C;
}

.cc-event small {
    color:#9096A4;
}

.cc-scan {
    position:absolute;
    right:30px;
    top:-25px;
    width:155px;
    height:155px;
    opacity:.55;
    border-radius:50%;
    background:
        repeating-radial-gradient(
            circle,transparent 0 18px,
            #A8F5D825 19px 20px
        );
}

.cc-scan::after {
    content:"";
    position:absolute;
    inset:0;
    border-radius:50%;
    background:conic-gradient(transparent 75%,#A8F5D855,transparent);
    animation:cc-rotate 8s linear infinite;
}

@keyframes cc-rotate {
    to {transform:rotate(360deg)}
}

@media(prefers-reduced-motion:reduce) {
    .cc-scan::after {animation:none}
}

@media(max-width:1050px) {
    .cc-three {
        grid-template-columns:repeat(2,minmax(0,1fr));
    }
}

@media(max-width:700px) {
    .cc-four {
        grid-template-columns:repeat(2,minmax(0,1fr));
    }

    .cc-three,.cc-two {
        grid-template-columns:1fr;
    }

    .cc-scan {display:none}
    .cc-heading {font-size:23px}
}
</style>
"""



def show_security_overview(token):

    auth.require_role(token, "admin")

    from visual_theme import apply_visual_theme
    from secure_architecture import show_secure_architecture

    apply_visual_theme()
    st.html(CSS + COMPACT_CSS)

    total, allowed, blocked, events = get_snapshot(token)
    other = total - allowed - blocked


    if "soc_health" not in st.session_state:
        try:
            st.session_state.soc_health = check_all_services()
            st.session_state.soc_health_time = datetime.now().strftime("%H:%M:%S")
        except Exception:
            st.session_state.soc_health = []
            st.session_state.soc_health_time = "Unavailable"

    auth.require_role(token, "admin")

    lime = "#A8F5D8"
    red = "#FF718B"
    violet = "#B0AEF5"
    gold = "#F4C978"

    def tag(text, color):
        return f'<span class="cc-tag" style="--tag:{color}">{safe(text)}</span>'

    def detail(label, value):
        return (
            f'<div class="cc-row"><span>{safe(label)}</span>'
            f'<strong>{safe(value)}</strong></div>'
        )

    def stat(icon, label, value, color, note):
        return f"""
        <div class="cc-card cc-stat" style="--accent:{color}">
            <div class="cc-stat-icon">{icon}</div>
            <div class="cc-caption">{safe(label)}</div>
            <div class="cc-stat-value">{safe(value)}</div>
            <div class="cc-caption">{safe(note)}</div>
        </div>
        """

    allow_pct = allowed / total * 100 if total else 0
    block_pct = blocked / total * 100 if total else 0

    ring = (
        f"conic-gradient({lime} 0% {allow_pct}%,"
        f"{red} {allow_pct}% {allow_pct+block_pct}%,"
        f"{gold} {allow_pct+block_pct}% 100%)"
        if total else "#344873"
    )

    activity = ""

    for event_id, sender, receiver, decision in events:

        status = str(decision).upper()

        color = (
            lime if status in ["ALLOW", "ALLOWED"]
            else red if status in ["BLOCK", "BLOCKED"]
            else gold
        )

        route = safe(
            f"{sender or 'System'} -> {receiver or 'System'}"
        )

        activity += f"""
        <div class="cc-event">
            <small>#{safe(str(event_id))}</small>
            <span>{route}</span>
            {tag(status, color)}
        </div>
        """

    st.html(f"""
    <div class="cc">

        <div class="cc-head">
            <div class="cc-label">ZERO TRUST / OPERATIONS</div>
            <div class="cc-heading">Security Command Center</div>
            <div class="cc-caption">
                Security monitoring &amp; verified agent communication
            </div>
        </div>

        <div class="cc-grid cc-four">
            {stat("&#9672;", "Audit Events", f"{total:,}", violet, "Recorded security activity")}
            {stat("&#10003;", "Allowed Events", f"{allowed:,}", lime, "Authorized decisions")}
            {stat("&#8856;", "Blocked Events", f"{blocked:,}", red, "Denied decisions")}
            {stat("&#9679;", "Other Events", f"{other:,}", gold, "Other decisions")}
        </div>

    </div>
    """)

    show_secure_architecture(st.session_state.soc_health)

    st.caption(
        "Service health last checked: "
        + st.session_state.soc_health_time
    )

    def refresh_health():
        st.session_state.pop("soc_health", None)

    st.button(
        "Refresh service health",
        key="cc_refresh_health",
        icon=":material/refresh:",
        on_click=refresh_health
    )

    st.html(f"""
    <div class="cc">

        <div class="cc-grid cc-two">

            <div class="cc-card">
                <div class="cc-title">Decision Distribution</div>
                <div class="cc-caption">Recorded security decisions</div>

                <div class="cc-ring" style="background:{ring}">
                    <div class="cc-ring-inner">
                        <strong>{total:,}</strong>
                        <small>TOTAL EVENTS</small>
                    </div>
                </div>

                {detail("Allowed", f"{allowed:,}")}
                {detail("Blocked", f"{blocked:,}")}
                {detail("Other", f"{other:,}")}
            </div>

            <div class="cc-card">
                <div class="cc-title">Recent Security Activity</div>
                <div class="cc-caption">Latest recorded audit events</div>
                {activity or "No audit records available."}
            </div>

        </div>


    </div>
    """)


