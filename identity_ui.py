
import streamlit as st
from html import escape

LIME = "#A8F5D8"
VIOLET = "#B0AEF5"
RED = "#FF718B"
GOLD = "#F4C978"

def header(label, title, subtitle):
    from visual_theme import apply_visual_theme
    apply_visual_theme()

    st.html(f'''
    <style>
    .id-head {{
        background:linear-gradient(110deg,#203359,#101B35);
        border:1px solid #344873;
        border-radius:12px;
        padding:18px 22px;
    }}
    .id-label {{
        color:#B0AEF5;
        font-size:10px;
        font-weight:800;
        letter-spacing:2px;
    }}
    .id-title {{
        font-size:28px;
        font-weight:800;
        color:#F5F7FF;
        margin:5px 0;
    }}
    .id-caption {{
        color:#B8C6DF;
        font-size:12px;
    }}
    .id-grid {{
        display:grid;
        grid-template-columns:repeat(3,minmax(0,1fr));
        gap:12px;
    }}
    .id-card {{
        background:linear-gradient(145deg,#162544,#101B35);
        border:1px solid #344873;
        border-top:2px solid var(--accent);
        border-radius:10px;
        padding:16px;
    }}
    .id-value {{
        color:var(--accent);
        font-size:27px;
        font-weight:800;
        margin-top:5px;
    }}
    .id-user {{
        display:flex;
        gap:12px;
        align-items:center;
        padding:13px;
        border:1px solid #344873;
        border-radius:9px;
        background:#162544;
        margin-bottom:9px;
    }}
    .id-avatar {{
        width:38px;
        height:38px;
        display:grid;
        place-items:center;
        background:#B0AEF518;
        color:#B0AEF5;
        border-radius:8px;
        font-weight:800;
        flex-shrink:0;
    }}
    .id-name {{
        color:#F5F7FF;
        font-weight:750;
        font-size:14px;
        overflow-wrap:anywhere;
    }}
    .id-status {{
        margin-left:auto;
        color:var(--accent);
        font-size:11px;
        font-weight:750;
    }}
    .id-policy {{
        background:#162544;
        border:1px solid #344873;
        border-radius:10px;
        padding:14px;
        margin-bottom:10px;
    }}
    .stApp .st-key-admin_terminate_session button {{
        background:#FF718B15 !important;
        color:#FF718B !important;
        border:1px solid #FF718B50 !important;
    }}
    @media(max-width:700px) {{
        .id-grid {{grid-template-columns:1fr}}
    }}
    </style>

    <div class="id-head">
        <div class="id-label">{escape(label)}</div>
        <div class="id-title">{escape(title)}</div>
        <div class="id-caption">{escape(subtitle)}</div>
    </div>
    ''')

def metrics(items):
    content = ""

    for label,value,color in items:
        content += f'''
        <div class="id-card" style="--accent:{color}">
            <div class="id-caption">{escape(str(label))}</div>
            <div class="id-value">{escape(str(value))}</div>
        </div>
        '''

    st.html('<div class="id-grid">'+content+'</div>')

def account_card(account):
    name = str(account["username"])
    role = str(account["role"])
    status = str(account["status"])

    color = LIME if status == "ACTIVE" else RED if status == "LOCKED" else GOLD

    st.html(f'''
    <div class="id-user">
        <div class="id-avatar">{escape(name[:1].upper())}</div>
        <div>
            <div class="id-name">{escape(name)}</div>
            <div class="id-caption">{escape(role.title())}</div>
            <div class="id-caption">
                Failed attempts:
                {escape(str(account.get("failed_attempts",0)))}
            </div>
        </div>
        <div class="id-status" style="--accent:{color}">
            &#9679; {escape(status)}
        </div>
    </div>
    ''')

def policy(title, description):
    st.html(f'''
    <div class="id-policy">
        <strong>{escape(title)}</strong>
        <div class="id-caption" style="margin-top:6px">
            {escape(description)}
        </div>
    </div>
    ''')
