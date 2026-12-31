
import streamlit as st
from html import escape

def show_brand(user):

    name = escape(str(user["username"]))
    role = "Administrator" if user["role"] == "admin" else "Customer"

    st.html('''
    <style>
    .zt-brand {
        display:flex;
        align-items:center;
        gap:12px;
        padding:8px 0 14px;
    }

    .zt-brand-icon {
        width:40px;
        height:44px;
        flex-shrink:0;
        display:grid;
        place-items:center;
        background:linear-gradient(145deg,#DBFF85,#A6DB32);
        color:#080D20;
        clip-path:polygon(50% 0,100% 18%,94% 65%,50% 100%,6% 65%,0 18%);
        font-size:25px;
        font-weight:900;
    }

    .zt-brand-name {
        color:#F5F7FF;
        font-size:21px;
        font-weight:850;
        letter-spacing:-1px;
        line-height:1.2;
    }

    .zt-brand-name span {
        color:#A8F5D8;
    }

    .zt-brand-caption {
        color:#9299A7;
        font-size:8px;
        letter-spacing:1.6px;
        margin-top:5px;
    }

    .zt-account {
        background:linear-gradient(135deg,#23252D,#101B35);
        padding:12px;
        border:1px solid #353942;
        border-radius:10px;
    }

    .zt-account-main {
        display:flex;
        align-items:center;
        gap:10px;
    }

    .zt-avatar {
        width:35px;
        height:35px;
        display:grid;
        place-items:center;
        background:#B0AEF520;
        color:#B0AEF5;
        border-radius:8px;
        font-weight:800;
        flex-shrink:0;
    }

    .zt-role {
        color:#F5F7FF;
        font-size:13px;
        font-weight:700;
    }

    .zt-name {
        color:#9DA4B2;
        font-size:11px;
        overflow-wrap:anywhere;
    }

    .zt-session {
        display:flex;
        align-items:center;
        gap:7px;
        border-top:1px solid #353942;
        margin-top:10px;
        padding-top:9px;
        color:#A8F5D8;
        font-size:10px;
    }

    .zt-dot {
        width:7px;
        height:7px;
        background:#A8F5D8;
        border-radius:50%;
        box-shadow:0 0 8px #C6F65570;
    }

    .zt-rbac {
        margin-left:auto;
        color:#9DA4B2;
        font-size:9px;
    }

    .stApp section[data-testid="stSidebar"]
    .st-key-zt_secure_logout button {
        background:#F4778110 !important;
        color:#F47781 !important;
        border:1px solid #F4778140 !important;
        border-radius:8px !important;
    }

    .stApp section[data-testid="stSidebar"]
    .st-key-zt_secure_logout button:hover {
        background:#F4778125 !important;
        border-color:#F47781 !important;
    }
    </style>
    ''')

    st.html(f'''
    <div class="zt-brand">
        <div class="zt-brand-icon">&#10003;</div>
        <div>
            <div class="zt-brand-name">ZERO<span>TRUST.</span></div>
            <div class="zt-brand-caption">SECURITY INTELLIGENCE</div>
        </div>
    </div>

    <div class="zt-account">
        <div class="zt-account-main">
            <div class="zt-avatar">{role[0]}</div>
            <div>
                <div class="zt-role">{role}</div>
                <div class="zt-name">{name}</div>
            </div>
        </div>

        <div class="zt-session">
            <span class="zt-dot"></span>
            Session verified
            <span class="zt-rbac">RBAC</span>
        </div>
    </div>
    ''')
