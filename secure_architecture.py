from html import escape
import streamlit as st

def show_secure_architecture(services):

    health = {
        str(s["service"]): str(s["status"])
        for s in services
    }

    def agent(name, symbol, description):
        status = health.get(name, "UNKNOWN")
        color = "#A8F5D8" if status == "ONLINE" else "#F47781"

        return f"""
        <div class="net-agent">
            <div class="net-icon">{symbol}</div>
            <div class="net-name">{escape(name)}</div>
            <div class="net-desc">{escape(description)}</div>
            <div class="net-status" style="color:{color}">
                &#9679; {escape(status)}
            </div>
        </div>
        """

    st.html(f"""
    <style>
    .net-panel {{
        background:
            radial-gradient(ellipse at 50% 45%,
            #A8F5D809, transparent 55%),
            #17191F;
        border:1px solid #203359;
        border-radius:13px;
        padding:12px;
        margin-bottom:12px;
    }}

    .net-heading {{
        font-size:18px;
        font-weight:750;
        color:#F5F7FF;
    }}

    .net-caption {{
        color:#9CA3B1;
        font-size:11px;
        margin-top:4px;
    }}

    .net-customer {{
        width:170px;
        margin:15px auto 0;
        border:1px solid #B0AEF550;
        border-radius:8px;
        background:#B0AEF512;
        color:#CFC1FF;
        padding:10px;
        text-align:center;
        font-size:12px;
    }}

    .net-line {{
        height:18px;
        width:1px;
        background:#A8F5D8;
        margin:auto;
    }}

    .net-gateway {{
        width:min(270px,100%);
        box-sizing:border-box;
        margin:auto;
        padding:14px;
        text-align:center;
        border:1px solid #A8F5D880;
        border-radius:10px;
        background:linear-gradient(
            145deg,#293323,#1B211B
        );
        color:#A8F5D8;
        box-shadow:0 0 22px #A8F5D80D;
        font-weight:750;
        font-size:14px;
    }}

    .net-branch {{
        width:66.66%;
        height:17px;
        border-top:1px solid #829C49;
        border-left:1px solid #829C49;
        border-right:1px solid #829C49;
        margin:auto;
        position:relative;
    }}

    .net-branch::after {{
        content:"";
        position:absolute;
        left:50%;
        top:0;
        height:17px;
        border-left:1px solid #829C49;
    }}

    .net-agents {{
        display:grid;
        grid-template-columns:repeat(3,minmax(0,1fr));
        gap:12px;
    }}

    .net-agent {{
        background:linear-gradient(145deg,#252832,#1C1E24);
        border:1px solid #414653;
        border-radius:9px;
        padding:8px;
        text-align:center;
        transition:border-color .2s,transform .2s;
    }}

    .net-agent:hover {{
        transform:translateY(-3px);
        border-color:#B0AEF5;
    }}

    .net-icon {{
        font-size:24px;
        color:#B0AEF5;
    }}

    .net-name {{
        font-size:12px;
        color:#F3F4F7;
        font-weight:700;
    }}

    .net-desc {{
        font-size:10px;
        color:#9CA3B1;
        margin:4px 0 8px;
    }}

    .net-status {{
        font-size:10px;
        font-weight:700;
    }}

    .net-controls {{
        display:grid;
        grid-template-columns:repeat(4,minmax(0,1fr));
        gap:8px;
        margin-top:16px;
    }}

    .net-control {{
        background:#22252D;
        border:1px solid #343844;
        border-radius:6px;
        padding:9px 4px;
        text-align:center;
        font-size:10px;
        color:#C8C0EA;
    }}

    @media(max-width:650px) {{
        .net-controls {{
            grid-template-columns:repeat(2,1fr);
        }}
    }}

    @media(prefers-reduced-motion:reduce) {{
        .net-agent {{transition:none}}
    }}
    </style>

    <div class="net-panel">
        <div class="net-heading">
            Secure Agent Infrastructure
        </div>

        <div class="net-caption">
            Zero-Trust communication architecture
        </div>


        <div style="text-align:center;
                    padding:10px;
                    margin:10px 0;
                    color:#A8F5D8;
                    font-size:13px;
                    background:#101B35;
                    border-radius:8px;">
            Customer Request &rarr; Zero Trust Shield &rarr; Agents
        </div>

        <div class="net-agents">
            {agent("Support Agent","&#9672;","AI Intent Routing")}
            {agent("Inventory Agent","&#9638;","Product Operations")}
            {agent("Database Agent","&#9636;","Protected Data Access")}
        </div>

    </div>
    """)

    st.caption(
        "Logical architecture with last checked service statuses. "
        "Individual request traces are available in Live Agent Communication."
    )

