
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from pathlib import Path

import secure_access as auth

from remember_session import (
    restore_session,
    begin_persistent_login,
    finish_persistent_login
)
import project_store as store

from customer_workflow import run_intelligent_request as run_request


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="ZeroTrust Shield",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

BASE = Path(__file__).resolve().parent
EVALUATION = BASE / "evaluation" / "final_training"


# ==========================================
# PROFESSIONAL DESIGN
# ==========================================

st.markdown("""
<style>

.stApp {
    background: #080D20;
    color: #e2e8f0;
}

[data-testid="stSidebar"] {
    background: #101b2d;
    border-right: 1px solid #26364d;
}

[data-testid="stMetric"] {
    background: #203359;
    padding: 20px;
    border: 1px solid #293b53;
    border-radius: 14px;
}

[data-testid="stMetricValue"] {
    color: #39d9bc;
}

.stButton > button {
    border-radius: 9px;
    font-weight: 600;
    min-height: 42px;
}

.hero {
    background: linear-gradient(
        120deg, #142844, #102c38
    );
    border: 1px solid #284c60;
    padding: 30px;
    border-radius: 16px;
    margin-bottom: 24px;
}

.hero h1 {
    color: #f1f5f9;
    font-size: 34px;
    margin: 0;
}

.hero p {
    color: #a6bacd;
    margin-top: 10px;
}



/* ZT PREMIUM DASHBOARD */

[data-testid="stSidebar"] {
    background: linear-gradient(
        180deg, #101D30, #080D20
    );
    border-right: 1px solid #24394D;
}

[data-testid="stSidebar"] [role="radiogroup"] {
    gap: 5px;
}

[data-testid="stSidebar"] [role="radiogroup"] label {
    position: relative;
    width: 100%;
    min-height: 43px;
    padding: 10px 12px;
    border: 1px solid transparent;
    border-radius: 9px;
    transition: background .2s, border-color .2s;
    box-sizing: border-box;
}

[data-testid="stSidebar"] [role="radiogroup"] label:hover {
    background: #182D43;
    border-color: #344873;
}

[data-testid="stSidebar"] [role="radiogroup"]
label:has(input:checked) {
    background: linear-gradient(
        90deg, #164653, #143044
    );
    border-color: #286575;
    box-shadow: inset 3px 0 0 #A8F5D8;
}

[data-testid="stSidebar"] [role="radiogroup"]
label:has(input:checked) p {
    color: #A8F5D8 !important;
    font-weight: 700;
}

[data-testid="stSidebar"] [role="radiogroup"] label p {
    font-size: 13px;
}

[data-testid="stSidebar"] [role="radiogroup"]
label:focus-within {
    outline: 1px solid #A8F5D8;
}

[data-testid="stSidebar"] [role="radiogroup"]
label[data-baseweb="radio"] > div:first-of-type {
    opacity: 0;
    width: 0;
    min-width: 0;
    margin: 0;
}

[data-testid="stSidebar"] .stButton button {
    background: #281C2B;
    color: #FDA4AF;
    border: 1px solid #663647;
    min-height: 42px;
}

[data-testid="stSidebar"] .stButton button:hover {
    background: #492535;
    border-color: #FF718B;
}

[data-testid="stMetric"] {
    background: linear-gradient(
        135deg, #142338, #101D30
    );
    border: 1px solid #293F55;
    border-radius: 15px;
    padding: 16px;
    box-shadow: 0 8px 20px rgba(0,0,0,.12);
    transition: border-color .2s, transform .2s;
}

[data-testid="stMetric"]:hover {
    transform: translateY(-3px);
    border-color: #398091;
}

[data-testid="stMetricValue"] {
    font-size: 30px;
}

[data-testid="stMetricLabel"] p {
    font-size: 13px;
    color: #A6BACD;
}

.hero {
    background: linear-gradient(
        115deg, #152B44, #103440
    );
    padding: 22px 26px;
    border-radius: 16px;
    margin-bottom: 12px;
}

.hero h1 {
    font-size: 30px;
}

.hero p {
    font-size: 14px;
}

[data-testid="stDataFrame"] {
    border: 1px solid #263B50;
    border-radius: 10px;
    overflow: hidden;
}

[data-testid="stAppDeployButton"] {
    display: none !important;
}

@media (prefers-reduced-motion: reduce) {
    [data-testid="stMetric"],
    [data-testid="stSidebar"] label {
        transition: none !important;
        transform: none !important;
    }
}




/* COMPACT WORKSPACE NAVIGATION */

[data-testid="stSidebar"] [role="radiogroup"] {
    gap: 3px !important;
}

[data-testid="stSidebar"] [role="radiogroup"] label {
    width: 100% !important;
    min-height: 36px !important;
    padding: 7px 10px !important;
    margin: 0 !important;
}

[data-testid="stSidebar"] [role="radiogroup"] label p {
    font-size: 13px !important;
}


</style>
""", unsafe_allow_html=True)


# ==========================================
# SESSION STATE
# ==========================================

if "access_token" not in st.session_state:
    st.session_state.access_token = restore_session()

if "request_result" not in st.session_state:
    st.session_state.request_result = None


from workspace_nav import render_workspace_nav

def hero(title, subtitle):

    # Only fixed application headings are passed here.

    st.markdown(
        f"""
        <div class="hero">
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True
    )


def end_session():

    auth.logout(st.session_state.access_token)

    st.session_state.clear()

    st.rerun()


# ==========================================
# LOGIN PAGE
# ==========================================

def login_page():



    if st.session_state.get("_zt_pending_login"):
        finish_persistent_login()
        return

    notice = st.session_state.pop("_zt_login_error", None)

    if notice:
        st.error(notice)


    st.html('\n    <style>\n\n    .stApp {\n        background:\n            radial-gradient(\n                ellipse at 15% 25%,\n                #103247 0%,\n                transparent 40%\n            ),\n            radial-gradient(\n                ellipse at 90% 80%,\n                #102A38 0%,\n                transparent 35%\n            ),\n            #080D20;\n    }\n\n    [data-testid="stSidebar"],\n    [data-testid="stSidebarCollapsedControl"] {\n        display: none !important;\n    }\n\n    [data-testid="stHeader"] {\n        background: transparent;\n    }\n\n    .block-container {\n        max-width: 1280px;\n        padding-top: 2rem;\n        padding-bottom: 1rem;\n    }\n\n    .login-brand {\n        display: flex;\n        align-items: center;\n        justify-content: space-between;\n        padding: 15px 0 22px;\n        border-bottom: 1px solid #263B50;\n        margin-bottom: 30px;\n    }\n\n    .brand-name {\n        color: #F1F5F9;\n        font-size: 20px;\n        font-weight: 800;\n        letter-spacing: 2px;\n    }\n\n    .brand-icon {\n        color: #A8F5D8;\n        margin-right: 10px;\n    }\n\n    .secure-tag {\n        color: #A8F5D8;\n        background: #123143;\n        border: 1px solid #24566A;\n        border-radius: 30px;\n        padding: 7px 16px;\n        font-size: 10px;\n        font-weight: 700;\n        letter-spacing: 2px;\n    }\n\n    .login-hero {\n        padding: 15px 28px 15px 5px;\n        animation: loginEnter 0.65s ease both;\n    }\n\n    .login-eyebrow {\n        color: #A8F5D8;\n        font-size: 11px;\n        letter-spacing: 3px;\n        font-weight: 700;\n        margin-bottom: 17px;\n    }\n\n    .login-hero h1 {\n        color: #F8FAFC !important;\n        font-size: clamp(32px, 4vw, 54px);\n        font-weight: 800;\n        line-height: 1.12;\n        letter-spacing: -2px;\n        margin: 0;\n        padding: 0;\n    }\n\n    .gradient-text {\n        color: #A8F5D8;\n        background: linear-gradient(\n            90deg, #A8F5D8, #A8F5D8\n        );\n        -webkit-background-clip: text;\n        -webkit-text-fill-color: transparent;\n    }\n\n    .login-description {\n        color: #A6BACD;\n        font-size: 15px;\n        line-height: 1.7;\n        max-width: 440px;\n        margin-top: 18px;\n    }\n\n    .shield-stage {\n        position: relative;\n        max-width: 350px;\n        margin: 8px auto;\n    }\n\n    .shield-stage svg {\n        width: 100%;\n        height: auto;\n        display: block;\n    }\n\n    .shield-core {\n        transform-box: fill-box;\n        transform-origin: center;\n        animation: shieldFloat 4s ease-in-out infinite;\n    }\n\n    .orbit-ring {\n        transform-origin: 180px 140px;\n        animation: orbitRotate 24s linear infinite;\n    }\n\n    .pulse-node {\n        animation: nodePulse 2.8s ease-in-out infinite;\n    }\n\n    .login-features {\n        display: flex;\n        flex-wrap: wrap;\n        gap: 8px;\n        margin-top: 12px;\n    }\n\n    .login-feature {\n        background: #10283B;\n        border: 1px solid #244359;\n        color: #A5DDE5;\n        padding: 8px 12px;\n        border-radius: 7px;\n        font-size: 11px;\n    }\n\n    .login-form-heading {\n        margin-bottom: 15px;\n    }\n\n    .login-form-heading h2 {\n        font-size: 32px;\n        color: #F8FAFC !important;\n        margin: 6px 0;\n        font-weight: 750;\n    }\n\n    .login-form-heading p {\n        color: #B0AEF5;\n        font-size: 14px;\n        line-height: 1.6;\n    }\n\n    .auth-icon {\n        width: 49px;\n        height: 49px;\n        border-radius: 13px;\n        background: #153A48;\n        border: 1px solid #245D69;\n        display: flex;\n        align-items: center;\n        justify-content: center;\n        margin-bottom: 12px;\n    }\n\n    [data-testid="stForm"] {\n        background: linear-gradient(\n            145deg, #142338, #101B2D\n        );\n        border: 1px solid #2B425B !important;\n        border-radius: 20px !important;\n        padding: 30px !important;\n        box-shadow: 0 20px 60px rgba(0,0,0,.28);\n        animation: loginEnter 0.8s ease both;\n    }\n\n    [data-testid="stTextInput"] label p {\n        font-size: 12px;\n        color: #B8CBDD;\n        font-weight: 700;\n    }\n\n    [data-testid="stTextInput"] input {\n        min-height: 46px;\n        font-size: 14px;\n    }\n\n    [data-testid="stTextInput"]\n    [data-baseweb="input"] {\n        background: #0A1424;\n        border: 1px solid #30465E;\n        border-radius: 10px;\n    }\n\n    [data-testid="stTextInput"]\n    [data-baseweb="input"]:focus-within {\n        border-color: #A8F5D8;\n        box-shadow: 0 0 0 3px rgba(45,212,191,.10);\n    }\n\n    [data-testid="stFormSubmitButton"] button {\n        background: linear-gradient(\n            100deg, #0E7490, #0D9488\n        ) !important;\n        color: white !important;\n        min-height: 48px;\n        border: none;\n        border-radius: 10px;\n        font-size: 15px;\n        font-weight: 700;\n        transition: transform .2s, box-shadow .2s;\n    }\n\n    [data-testid="stFormSubmitButton"] button:hover {\n        transform: translateY(-2px);\n        box-shadow: 0 6px 24px rgba(13,148,136,.35);\n    }\n\n    .auth-note {\n        text-align: center;\n        color: #B0AEF5;\n        font-size: 11px;\n        padding-top: 10px;\n    }\n\n    .security-strip {\n        display: grid;\n        grid-template-columns: repeat(2, 1fr);\n        gap: 10px;\n        margin-top: 18px;\n    }\n\n    .security-tile {\n        background: #101D30;\n        border: 1px solid #263B50;\n        border-radius: 10px;\n        padding: 12px;\n        color: #A6BACD;\n        font-size: 11px;\n    }\n\n    .security-tile strong {\n        color: #A8F5D8;\n        display: block;\n        font-size: 12px;\n        margin-bottom: 4px;\n    }\n\n    .login-footer {\n        border-top: 1px solid #263B50;\n        text-align: center;\n        margin-top: 24px;\n        padding: 18px 0 5px;\n        font-size: 11px;\n        color: #7890A7;\n        letter-spacing: 1px;\n    }\n\n    @keyframes shieldFloat {\n        0%, 100% { transform: translateY(0); }\n        50% { transform: translateY(-7px); }\n    }\n\n    @keyframes orbitRotate {\n        from { transform: rotate(0deg); }\n        to { transform: rotate(360deg); }\n    }\n\n    @keyframes nodePulse {\n        0%, 100% { opacity: .55; }\n        50% { opacity: 1; }\n    }\n\n    @keyframes loginEnter {\n        from {\n            opacity: 0;\n            transform: translateY(10px);\n        }\n        to {\n            opacity: 1;\n            transform: translateY(0);\n        }\n    }\n\n    @media (max-width: 768px) {\n\n        .login-hero {\n            padding: 5px;\n        }\n\n        .brand-name {\n            font-size: 14px;\n            letter-spacing: 1px;\n        }\n\n        .secure-tag {\n            font-size: 9px;\n            padding: 6px 9px;\n        }\n\n        .shield-stage {\n            max-width: 240px;\n        }\n\n        [data-testid="stForm"] {\n            padding: 20px !important;\n        }\n    }\n\n    @media (prefers-reduced-motion: reduce) {\n\n        .shield-core,\n        .orbit-ring,\n        .pulse-node,\n        .login-hero,\n        [data-testid="stForm"] {\n            animation: none !important;\n        }\n\n    }\n\n    \n\n/* COMPACT LOGIN LAYOUT */\n\n.block-container {\n    padding-top: 1.4rem !important;\n    padding-bottom: .5rem !important;\n    max-width: 1240px;\n}\n\n.login-brand {\n    margin-bottom: 12px;\n    padding: 8px 0 14px;\n}\n\n.login-hero {\n    padding-top: 4px;\n}\n\n.login-hero h1 {\n    font-size: clamp(30px, 3.6vw, 48px);\n}\n\n.login-eyebrow {\n    margin-bottom: 10px;\n}\n\n.login-description {\n    font-size: 14px;\n    margin-top: 12px;\n    line-height: 1.55;\n}\n\n.shield-stage {\n    max-width: 300px;\n    margin: 0 auto;\n}\n\n[data-testid="stForm"] {\n    padding: 22px !important;\n}\n\n.login-form-heading {\n    margin-bottom: 4px;\n}\n\n.login-form-heading h2 {\n    font-size: 28px;\n}\n\n.auth-icon {\n    width: 40px;\n    height: 40px;\n    margin-bottom: 6px;\n}\n\n[data-testid="stTextInput"] input {\n    min-height: 40px;\n}\n\n[data-testid="stFormSubmitButton"] button {\n    min-height: 42px;\n}\n\n.security-strip {\n    gap: 7px;\n    margin-top: 0;\n}\n\n.security-tile {\n    padding: 9px;\n}\n\n.login-footer {\n    margin-top: 10px;\n    padding: 10px 0 0;\n    font-size: 10px;\n}\n\n/* CSS CYBERSECURITY SHIELD */\n\n.zt-visual {\n    position: relative;\n    width: 100%;\n    height: 240px;\n    display: flex;\n    align-items: center;\n    justify-content: center;\n    isolation: isolate;\n}\n\n.zt-ring {\n    position: absolute;\n    border: 1px dashed #286078;\n    border-radius: 50%;\n    animation: ztRotate 20s linear infinite;\n}\n\n.ring-one {\n    width: 230px;\n    height: 230px;\n}\n\n.ring-two {\n    width: 190px;\n    height: 190px;\n    border-color: #22768A;\n    animation-direction: reverse;\n}\n\n.ring-three {\n    width: 150px;\n    height: 150px;\n    border-color: #24566A;\n}\n\n.zt-shield {\n    position: relative;\n    width: 122px;\n    height: 146px;\n    background: linear-gradient(\n        145deg, #A8F5D8, #A8F5D8\n    );\n    clip-path: polygon(\n        50% 0%, 98% 18%, 92% 65%,\n        78% 83%, 50% 100%, 22% 83%,\n        8% 65%, 2% 18%\n    );\n    animation: shieldFloat 4s ease-in-out infinite;\n    z-index: 3;\n}\n\n.zt-shield-inner {\n    position: absolute;\n    inset: 3px;\n    background: linear-gradient(\n        145deg, #15465B, #0B2238\n    );\n    clip-path: inherit;\n    display: flex;\n    justify-content: center;\n    align-items: center;\n}\n\n.zt-lock {\n    position: relative;\n    width: 43px;\n    height: 34px;\n    margin-top: 15px;\n    border-radius: 6px;\n    background: #A8F5D8;\n}\n\n.zt-lock::before {\n    content: "";\n    position: absolute;\n    width: 27px;\n    height: 25px;\n    top: -20px;\n    left: 8px;\n    border: 5px solid #A8F5D8;\n    border-bottom: none;\n    border-radius: 20px 20px 0 0;\n    box-sizing: border-box;\n}\n\n.zt-keyhole {\n    position: absolute;\n    width: 7px;\n    height: 16px;\n    left: 18px;\n    top: 9px;\n    border-radius: 8px;\n    background: #0B2238;\n}\n\n.zt-node {\n    position: absolute;\n    width: 8px;\n    height: 8px;\n    border-radius: 50%;\n    background: #A8F5D8;\n    box-shadow: 0 0 13px #A8F5D8;\n    animation: nodePulse 2.8s ease-in-out infinite;\n}\n\n.node-one { top: 30px; left: 19%; }\n.node-two { top: 30px; right: 19%; }\n.node-three { bottom: 30px; left: 19%; }\n.node-four { bottom: 30px; right: 19%; }\n\n.zt-scan {\n    position: absolute;\n    width: 75%;\n    height: 1px;\n    top: 20%;\n    background: linear-gradient(\n        90deg, transparent, #A8F5D8, transparent\n    );\n    opacity: .55;\n    animation: ztScan 3s ease-in-out infinite;\n    z-index: 4;\n}\n\n/* SMALL LOGIN FORM ICON */\n\n.zt-mini-shield {\n    width: 23px;\n    height: 27px;\n    background: #A8F5D8;\n    clip-path: polygon(\n        50% 0%, 96% 18%, 90% 65%,\n        50% 100%, 10% 65%, 4% 18%\n    );\n    position: relative;\n}\n\n.zt-mini-shield::after {\n    content: "";\n    position: absolute;\n    width: 6px;\n    height: 11px;\n    top: 5px;\n    left: 8px;\n    border-right: 3px solid #103247;\n    border-bottom: 3px solid #103247;\n    transform: rotate(45deg);\n}\n\n@keyframes ztRotate {\n    from { transform: rotate(0deg); }\n    to { transform: rotate(360deg); }\n}\n\n@keyframes ztScan {\n    0%, 100% { top: 20%; opacity: 0; }\n    50% { top: 80%; opacity: .7; }\n}\n\n@media (max-width: 768px) {\n\n    .zt-visual {\n        height: 240px;\n    }\n\n    .login-hero h1 {\n        font-size: 34px;\n    }\n}\n\n@media (prefers-reduced-motion: reduce) {\n\n    .zt-ring,\n    .zt-node,\n    .zt-shield,\n    .zt-scan {\n        animation: none !important;\n    }\n}\n\n\n\n\n/* ==========================================\n   PREMIUM 3D FLOATING SHIELD\n========================================== */\n\n.shield-stage {\n    max-width: 370px !important;\n    margin: 0 auto !important;\n}\n\n.zt-visual {\n    height: 255px !important;\n    perspective: 700px;\n    perspective-origin: 50% 45%;\n    overflow: visible;\n}\n\n/* FLOATING 3D OBJECT */\n\n.zt-levitate {\n    position: relative;\n    width: 150px;\n    height: 180px;\n    transform-style: preserve-3d;\n    transform-origin: center;\n    z-index: 5;\n    animation: ztLevitate 5s ease-in-out infinite;\n}\n\n.zt-depth,\n.zt-shield {\n    position: absolute;\n    inset: 0;\n    width: 150px !important;\n    height: 180px !important;\n\n    clip-path: polygon(\n        50% 0%, 98% 18%, 94% 52%,\n        86% 71%, 72% 86%, 50% 100%,\n        28% 86%, 14% 71%, 6% 52%,\n        2% 18%\n    );\n}\n\n/* METALLIC DEPTH LAYERS */\n\n.zt-depth {\n    background: linear-gradient(\n        115deg,\n        #123547 0%,\n        #25889D 35%,\n        #176578 65%,\n        #0B293E 100%\n    );\n}\n\n.depth-1 { transform: translateZ(-24px); }\n.depth-2 { transform: translateZ(-20px); }\n.depth-3 { transform: translateZ(-16px); }\n.depth-4 { transform: translateZ(-12px); }\n.depth-5 { transform: translateZ(-8px); }\n.depth-6 { transform: translateZ(-4px); }\n\n/* POLISHED METALLIC FRONT */\n\n.zt-shield {\n    animation: none !important;\n    transform: translateZ(1px);\n\n    background: linear-gradient(\n        135deg,\n        #D7FFFF 0%,\n        #85F5FF 12%,\n        #2996B0 30%,\n        #123B50 48%,\n        #36C8D2 65%,\n        #8AFFF1 82%,\n        #13758C 100%\n    ) !important;\n}\n\n.zt-shield-inner {\n    inset: 7px !important;\n\n    background:\n\n        repeating-linear-gradient(\n            60deg,\n            transparent 0px,\n            transparent 13px,\n            rgba(103,232,249,.09) 14px,\n            transparent 15px\n        ),\n\n        repeating-linear-gradient(\n            -60deg,\n            transparent 0px,\n            transparent 13px,\n            rgba(103,232,249,.09) 14px,\n            transparent 15px\n        ),\n\n        radial-gradient(\n            ellipse at 25% 10%,\n            #357C8F,\n            #103A50 45%,\n            #081C30 100%\n        ) !important;\n}\n\n.zt-glass-shine {\n    position: absolute;\n    inset: 0;\n\n    background: linear-gradient(\n        125deg,\n        rgba(255,255,255,.30),\n        rgba(103,232,249,.07) 33%,\n        transparent 55%,\n        rgba(45,212,191,.12) 100%\n    );\n\n    pointer-events: none;\n}\n\n/* EMBOSSED GLOWING LOCK */\n\n.zt-lock {\n    width: 51px !important;\n    height: 40px !important;\n    border-radius: 8px !important;\n\n    background: linear-gradient(\n        145deg,\n        #B7FFF7,\n        #A8F5D8 40%,\n        #0891B2 100%\n    ) !important;\n\n    box-shadow:\n        0 0 20px rgba(45,212,191,.5),\n        4px 5px 0 #0B6275,\n        inset 1px 2px 3px rgba(255,255,255,.7);\n\n    z-index: 2;\n}\n\n.zt-lock::before {\n    width: 32px !important;\n    height: 28px !important;\n    left: 9px !important;\n    top: -23px !important;\n\n    border-color: #A8F5D8 !important;\n\n    filter: drop-shadow(\n        0 0 5px rgba(45,212,191,.5)\n    );\n}\n\n.zt-keyhole {\n    left: 22px !important;\n    top: 11px !important;\n    width: 8px !important;\n    height: 19px !important;\n    background: #083344 !important;\n}\n\n/* HOLOGRAPHIC FLOOR */\n\n.zt-floor-glow {\n    position: absolute;\n    width: 175px;\n    height: 27px;\n    bottom: 8px;\n    left: 50%;\n\n    background: radial-gradient(\n        ellipse,\n        rgba(94,234,212,.9),\n        rgba(8,145,178,.35) 35%,\n        transparent 75%\n    );\n\n    filter: blur(6px);\n    border-radius: 50%;\n    animation: ztFloorPulse 5s ease-in-out infinite;\n}\n\n.zt-floor-ring {\n    position: absolute;\n    width: 210px;\n    height: 35px;\n    bottom: 4px;\n    left: 50%;\n\n    transform: translateX(-50%);\n    border-radius: 50%;\n    border: 1px solid rgba(45,212,191,.25);\n\n    box-shadow:\n        0 0 22px rgba(45,212,191,.12),\n        inset 0 0 15px rgba(45,212,191,.1);\n}\n\n/* NEON ORBITAL RINGS */\n\n.zt-ring {\n    opacity: .65;\n    box-shadow: 0 0 12px rgba(8,145,178,.08);\n}\n\n.zt-orbit-back,\n.zt-orbit-front {\n    position: absolute;\n    left: 50%;\n    top: 50%;\n    width: 265px;\n    height: 90px;\n    border-radius: 50%;\n\n    transform: translate(-50%, -50%) rotate(-18deg);\n\n    pointer-events: none;\n}\n\n.zt-orbit-back {\n    border: 1px solid rgba(34,211,238,.4);\n    z-index: 1;\n}\n\n.zt-orbit-front {\n    border: 2px solid transparent;\n    border-bottom-color: #A8F5D8;\n    border-right-color: #A8F5D8;\n\n    filter: drop-shadow(0 0 6px #A8F5D8);\n\n    animation: ztOrbitTilt 7s ease-in-out infinite;\n    z-index: 7;\n}\n\n/* GLOWING NETWORK NODES */\n\n.zt-node,\n.zt-particle {\n    background: radial-gradient(\n        circle at 30% 30%,\n        #E0FFFF,\n        #A8F5D8 30%,\n        #0D9488 75%\n    ) !important;\n\n    box-shadow:\n        0 0 7px #A8F5D8,\n        0 0 18px rgba(45,212,191,.6);\n}\n\n.zt-node {\n    width: 10px !important;\n    height: 10px !important;\n}\n\n.zt-particle {\n    position: absolute;\n    width: 4px;\n    height: 4px;\n    border-radius: 50%;\n    animation: ztParticle 4s ease-in-out infinite;\n}\n\n.particle-1 {\n    top: 15%;\n    left: 32%;\n}\n\n.particle-2 {\n    top: 42%;\n    right: 10%;\n    animation-delay: 1s;\n}\n\n.particle-3 {\n    bottom: 20%;\n    left: 12%;\n    animation-delay: 2s;\n}\n\n/* SMOOTH FLOATING ANIMATIONS */\n\n@keyframes ztLevitate {\n\n    0%, 100% {\n        transform:\n            translateY(-5px)\n            rotateY(-19deg)\n            rotateX(7deg);\n    }\n\n    50% {\n        transform:\n            translateY(-21px)\n            rotateY(16deg)\n            rotateX(2deg);\n    }\n}\n\n@keyframes ztFloorPulse {\n\n    0%, 100% {\n        transform: translateX(-50%) scale(1);\n        opacity: .85;\n    }\n\n    50% {\n        transform: translateX(-50%) scale(.8);\n        opacity: .45;\n    }\n}\n\n@keyframes ztOrbitTilt {\n\n    0%, 100% {\n        transform:\n            translate(-50%, -50%)\n            rotate(-18deg);\n    }\n\n    50% {\n        transform:\n            translate(-50%, -50%)\n            rotate(10deg);\n    }\n}\n\n@keyframes ztParticle {\n\n    0%, 100% {\n        transform: translateY(0);\n        opacity: .3;\n    }\n\n    50% {\n        transform: translateY(-12px);\n        opacity: 1;\n    }\n}\n\n/* REMOVE STREAMLIT DEPLOY BUTTON */\n\n[data-testid="stAppDeployButton"] {\n    display: none !important;\n}\n\n/* RESPONSIVE SHIELD */\n\n@media (max-width: 768px) {\n\n    .zt-visual {\n        transform: scale(.88);\n        height: 240px !important;\n    }\n}\n\n@media (prefers-reduced-motion: reduce) {\n\n    .zt-levitate,\n    .zt-orbit-front,\n    .zt-floor-glow,\n    .zt-particle {\n        animation: none !important;\n    }\n\n    .zt-levitate {\n        transform: rotateY(-15deg);\n    }\n\n    .zt-floor-glow {\n        transform: translateX(-50%);\n    }\n}\n\n\n\n/* FINAL OBSIDIAN LOGIN DESIGN */\n\n.stApp {\n    background:\n        radial-gradient(\n            ellipse at 15% 45%,\n            #B0AEF510,\n            transparent 45%\n        ),\n        radial-gradient(\n            ellipse at 85% 20%,\n            #A8F5D807,\n            transparent 35%\n        ),\n        #080D20 !important;\n}\n\n.block-container {\n    max-width:1240px !important;\n    padding-top:1.7rem !important;\n    padding-bottom:.7rem !important;\n}\n\n.zt-final-brand {\n    display:flex;\n    align-items:center;\n    justify-content:space-between;\n    gap:15px;\n    border-bottom:1px solid #344873;\n    padding:8px 0 17px;\n    margin-bottom:12px;\n}\n\n.zt-brand-left {\n    display:flex;\n    align-items:center;\n    gap:12px;\n}\n\n.zt-brand-shield {\n    width:39px;\n    height:45px;\n    background:linear-gradient(140deg,#D4FFEE,#A8F5D8);\n    clip-path:polygon(\n        50% 0%,98% 20%,88% 70%,50% 100%,12% 70%,2% 20%\n    );\n    display:grid;\n    place-items:center;\n    color:#101B35;\n    font-size:24px;\n    font-weight:900;\n}\n\n.zt-brand-title {\n    font-size:23px;\n    font-weight:900;\n    color:#F5F7FF;\n    letter-spacing:-1px;\n}\n\n.zt-brand-small {\n    font-size:8px;\n    letter-spacing:2.5px;\n    color:#B8C6DF;\n}\n\n.zt-access-tag {\n    border:1px solid #B0AEF540;\n    background:#B0AEF50C;\n    color:#B0AEF5;\n    border-radius:6px;\n    padding:8px 12px;\n    font-size:10px;\n    font-weight:750;\n    letter-spacing:1px;\n}\n\n.zt-final-hero {\n    position:relative;\n    overflow:hidden;\n    padding:18px 16px 15px;\n    background-image:\n        radial-gradient(#B0AEF513 1px,transparent 1px);\n    background-size:22px 22px;\n    border:1px solid #344873;\n    border-radius:16px;\n}\n\n.zt-hero-label {\n    color:#B0AEF5;\n    font-size:10px;\n    font-weight:800;\n    letter-spacing:2px;\n}\n\n.zt-final-hero h1 {\n    font-size:clamp(31px,3.7vw,53px) !important;\n    line-height:1.04;\n    letter-spacing:-2px;\n    color:#F5F7FF;\n    padding:0;\n    margin:12px 0;\n}\n\n.zt-final-hero h1 span {\n    color:#A8F5D8;\n}\n\n.zt-hero-description {\n    color:#B8C6DF;\n    font-size:13px;\n    line-height:1.65;\n    max-width:440px;\n}\n\n.zt-shield {\n    background:linear-gradient(\n        135deg,\n        #D4FFEE,\n        #A8F5D8 18%,\n        #6268EF 38%,\n        #243B72 50%,\n        #A8F5D8 72%,\n        #D4FFEE 90%\n    ) !important;\n}\n\n.zt-shield-inner {\n    background:\n        repeating-linear-gradient(\n            60deg,\n            transparent 0px,\n            transparent 13px,\n            #B0AEF510 14px,\n            transparent 15px\n        ),\n        radial-gradient(\n            ellipse at 25% 10%,\n            #243B72,\n            #101B35 45%,\n            #080D20 100%\n        ) !important;\n}\n\n.zt-depth {\n    background:linear-gradient(\n        110deg,#243B72,#6268EF,#243B72\n    ) !important;\n}\n\n.zt-lock {\n    background:linear-gradient(\n        145deg,#D4FFEE,#A8F5D8,#A8F5D8\n    ) !important;\n    box-shadow:\n        0 0 22px #A8F5D845,\n        4px 5px 0 #243B72,\n        inset 1px 2px 3px #FFFFFF88 !important;\n}\n\n.zt-lock::before {\n    border-color:#A8F5D8 !important;\n    filter:drop-shadow(0 0 5px #A8F5D844) !important;\n}\n\n.zt-keyhole {\n    background:#101B35 !important;\n}\n\n.zt-ring {\n    border-color:#B0AEF555 !important;\n    box-shadow:none !important;\n}\n\n.zt-node,\n.zt-particle {\n    background:#A8F5D8 !important;\n    box-shadow:0 0 12px #A8F5D866 !important;\n}\n\n.zt-orbit-front {\n    border-bottom-color:#B0AEF5 !important;\n    border-right-color:#B0AEF5 !important;\n    filter:drop-shadow(0 0 6px #B0AEF566) !important;\n}\n\n.zt-orbit-back {\n    border-color:#B0AEF550 !important;\n}\n\n.zt-floor-glow {\n    background:radial-gradient(\n        ellipse,\n        #A8F5D880,\n        #B0AEF522 45%,\n        transparent 75%\n    ) !important;\n}\n\n.zt-floor-ring {\n    border-color:#B0AEF545 !important;\n    box-shadow:none !important;\n}\n\n.zt-visual {\n    height:255px !important;\n}\n\n.zt-feature-grid {\n    display:grid;\n    grid-template-columns:repeat(3,minmax(0,1fr));\n    gap:8px;\n}\n\n.zt-feature-item {\n    text-align:center;\n    padding:10px 5px;\n    border:1px solid #B0AEF530;\n    background:#B0AEF509;\n    border-radius:7px;\n    color:#B0AEF5;\n    font-size:10px;\n    font-weight:650;\n}\n\n[data-testid="stForm"] {\n    background:linear-gradient(\n        145deg,#162544,#101B35\n    ) !important;\n    border:1px solid #344873 !important;\n    border-radius:16px !important;\n    padding:24px !important;\n    box-shadow:0 18px 45px #00000030 !important;\n}\n\n.login-form-heading h2 {\n    color:#F5F7FF !important;\n    font-size:29px !important;\n    letter-spacing:-1px;\n}\n\n.login-form-heading p {\n    color:#B8C6DF !important;\n}\n\n.auth-icon {\n    background:#A8F5D813 !important;\n    border:1px solid #A8F5D835 !important;\n}\n\n.zt-mini-shield {\n    background:#A8F5D8 !important;\n}\n\n.zt-mini-shield::after {\n    border-color:#101B35 !important;\n}\n\n[data-testid="stTextInput"] label {\n    color:#C7C9D2 !important;\n}\n\n[data-testid="stTextInput"] [data-baseweb="input"] {\n    background:#080D20 !important;\n    border:1px solid #344873 !important;\n    border-radius:8px !important;\n}\n\n[data-testid="stTextInput"] input {\n    color:#F5F7FF !important;\n    min-height:43px !important;\n}\n\n[data-testid="stTextInput"] [data-baseweb="input"]:focus-within {\n    border-color:#B0AEF5 !important;\n    box-shadow:0 0 0 3px #B0AEF516 !important;\n}\n\n[data-testid="stFormSubmitButton"] button {\n    background:linear-gradient(\n        100deg,#A8F5D8,#A8F5D8\n    ) !important;\n    color:#101B35 !important;\n    border:0 !important;\n    border-radius:8px !important;\n    font-weight:800 !important;\n    min-height:44px !important;\n}\n\n[data-testid="stFormSubmitButton"] button:hover {\n    box-shadow:0 0 25px #A8F5D830 !important;\n    transform:translateY(-1px);\n}\n\n.security-strip {\n    margin-top:2px !important;\n    gap:8px !important;\n}\n\n.security-tile {\n    background:#162544 !important;\n    border:1px solid #344873 !important;\n    color:#B8C6DF !important;\n    border-radius:8px !important;\n    padding:11px !important;\n}\n\n.security-tile strong {\n    color:#B0AEF5 !important;\n}\n\n.auth-note {\n    color:#B8C6DF !important;\n}\n\n.login-footer {\n    color:#B8C6DF !important;\n    border-color:#344873 !important;\n    margin-top:12px !important;\n}\n\n@media(max-width:768px) {\n    .zt-final-hero {\n        padding:15px;\n    }\n    .zt-hero-label {\n        font-size:9px;\n    }\n    .zt-brand-title {\n        font-size:18px;\n    }\n    .zt-access-tag {\n        font-size:8px;\n    }\n}\n\n@media(prefers-reduced-motion:reduce) {\n    .zt-final-hero *,\n    [data-testid="stForm"] {\n        animation:none !important;\n        transition:none !important;\n    }\n}\n</style>\n\n    \n<div class="zt-final-brand">\n    <div class="zt-brand-left">\n        <div class="zt-brand-shield">&#10003;</div>\n        <div>\n            <div class="zt-brand-title">\n                ZERO<span style="color:#A8F5D8">TRUST.</span>\n            </div>\n            <div class="zt-brand-small">\n                SECURITY INTELLIGENCE\n            </div>\n        </div>\n    </div>\n    <div class="zt-access-tag">SECURE ACCESS / 2026</div>\n</div>\n')


    st.html("""
    <style>
    @media(min-width:768px) {

        [data-testid="stHorizontalBlock"]:has(.zt-final-hero):has(.login-form-heading) {
            align-items:stretch !important;
        }

        [data-testid="stColumn"]:has(.zt-final-hero),
        [data-testid="stColumn"]:has(.login-form-heading) {
            display:flex !important;
            flex-direction:column !important;
        }

        [data-testid="stColumn"]:has(.zt-final-hero) > div,
        [data-testid="stColumn"]:has(.login-form-heading) > div {
            flex:1 !important;
        }

        [data-testid="stVerticalBlock"]:has(> [data-testid="stForm"]),
        [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .zt-final-hero) {
            height:100% !important;
        }

        [data-testid="stForm"]:has(.login-form-heading) {
            flex:1 !important;
            height:100% !important;
            box-sizing:border-box !important;
            display:flex !important;
            flex-direction:column !important;
        }

        [data-testid="stForm"]:has(.login-form-heading) > div {
            flex:1 !important;
            justify-content:space-between !important;
        }

        .zt-final-hero {
            box-sizing:border-box !important;
        }
    }
    </style>
    """)


    st.html("""
    <style>
    @media(min-width:1050px) {

        .zt-final-hero,
        [data-testid="stForm"]:has(.login-form-heading) {
            height:550px !important;
            min-height:550px !important;
            box-sizing:border-box !important;
            border-radius:16px !important;
        }

        .zt-final-hero {
            display:flex !important;
            flex-direction:column !important;
            justify-content:space-between !important;
            padding:20px !important;
        }

        .shield-stage {
            margin:0 auto !important;
        }

        [data-testid="stForm"]:has(.login-form-heading) {
            padding:26px !important;
            justify-content:center !important;
        }

        [data-testid="stForm"]:has(.login-form-heading) > div {
            justify-content:space-evenly !important;
        }
    }
    </style>
    """)

    left, right = st.columns(2, gap="medium")



    with left:

        st.html('\n<div class="zt-final-hero">\n\n    <div class="zt-hero-label">\n        NEXT-GENERATION AI DEFENSE\n    </div>\n\n    <h1>\n        Never trust.<br>\n        <span>Always verify.</span>\n    </h1>\n\n    <div class="zt-hero-description">\n        Intelligent threat detection and dynamic access\n        protection for multi-agent AI systems.\n        Every identity and request must be verified.\n    </div>\n\n<div class="shield-stage">\n\n                \n<div class="zt-visual">\n\n    <div class="zt-ring ring-one"></div>\n    <div class="zt-ring ring-two"></div>\n    <div class="zt-ring ring-three"></div>\n\n    <div class="zt-node node-one"></div>\n    <div class="zt-node node-two"></div>\n    <div class="zt-node node-three"></div>\n    <div class="zt-node node-four"></div>\n\n    \n<div class="zt-floor-glow"></div>\n<div class="zt-floor-ring"></div>\n<div class="zt-orbit-back"></div>\n\n<div class="zt-levitate">\n\n    <div class="zt-depth depth-1"></div>\n    <div class="zt-depth depth-2"></div>\n    <div class="zt-depth depth-3"></div>\n    <div class="zt-depth depth-4"></div>\n    <div class="zt-depth depth-5"></div>\n    <div class="zt-depth depth-6"></div>\n\n    <div class="zt-shield">\n\n        <div class="zt-shield-inner">\n\n            <div class="zt-glass-shine"></div>\n\n            <div class="zt-lock">\n                <div class="zt-keyhole"></div>\n            </div>\n\n        </div>\n\n    </div>\n\n</div>\n\n<div class="zt-orbit-front"></div>\n\n<div class="zt-particle particle-1"></div>\n<div class="zt-particle particle-2"></div>\n<div class="zt-particle particle-3"></div>\n\n\n\n</div>\n\n\n            </div>\n\n            \n\n    <div class="zt-feature-grid">\n\n        <div class="zt-feature-item">\n            AI THREAT DETECTION\n        </div>\n\n        <div class="zt-feature-item">\n            DYNAMIC TRUST\n        </div>\n\n        <div class="zt-feature-item">\n            SECURE AGENTS\n        </div>\n\n    </div>\n</div>\n')

    with right:

        with st.form(
            "login_form",
            clear_on_submit=True
        ):

            st.html("""
            <div class="login-form-heading">

                <div class="auth-icon">

                    
<div class="zt-mini-shield"></div>


                </div>

                <h2>Welcome back</h2>

                <p>
                    Authenticate to access your
                    secure workspace.
                </p>

            </div>
            """)

            username = st.text_input(
                "USERNAME",
                placeholder="Enter your username"
            )

            password = st.text_input(
                "PASSWORD",
                type="password", autocomplete="current-password",
                placeholder="Enter your password"
            )

            submitted = st.form_submit_button(
                "Secure Sign In",
                type="primary",
                use_container_width=True
            )

            st.html("""
            <div class="auth-note">
                Identity verification required
            </div>
            """)


        # Existing authentication logic preserved.

        if submitted:

            token = auth.login(username, password)

            if token:

                try:
                    auth.require_role(token, "admin")
                except PermissionError:
                    auth.logout(token)
                    st.error("Administrator access required.")
                    return
                try:

                    begin_persistent_login(token)

                except OSError:

                    auth.logout(token)

                    st.error(
                        "Session service could not start. "
                        "Check whether port 8512 is available."
                    )

                else:

                    st.rerun()

            else:

                st.error(
                    "Authentication failed. Check your "
                    "credentials or account lock status."
                )




# ==========================================
# TRUST SCORE VISUALIZATION
# ==========================================

def trust_gauge(score):

    color = (
        "#ef4444" if score <= 60
        else "#F4C978" if score < 90
        else "#A8F5D8"
    )

    fig = go.Figure(go.Indicator(

        mode="gauge+number",

        value=score,

        number={"suffix": "%"},

        title={"text": "Dynamic Trust Score"},

        gauge={

            "axis": {"range": [0, 100]},

            "bar": {"color": color},

            "steps": [
                {
                    "range": [0, 60],
                    "color": "#48202e"
                },
                {
                    "range": [60, 90],
                    "color": "#493c1c"
                },
                {
                    "range": [90, 100],
                    "color": "#123e35"
                }
            ],

            "threshold": {
                "line": {
                    "color": "#ef4444",
                    "width": 4
                },
                "value": 60
            }
        }
    ))

    fig.update_layout(

        height=270,

        paper_bgcolor="rgba(0,0,0,0)",

        font={"color": "#e2e8f0"},

        margin={
            "l": 25,
            "r": 25,
            "t": 50,
            "b": 15
        }
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# ==========================================
# CUSTOMER DASHBOARD
# ==========================================


def show_customer_overview(token):

    from customer_catalog import get_customer_products
    from customer_orders import get_customer_orders
    from customer_profile import get_customer_profile

    auth.require_role(token, "customer")

    profile = get_customer_profile(token)
    products = get_customer_products(token)
    orders = get_customer_orders(token)

    auth.require_role(token, "customer")

    hero(
        "Customer Overview",
        "Your secure shopping and account workspace."
    )

    st.subheader("Welcome, " + profile["username"])

    a, b, c, d = st.columns(4)

    a.metric("My Orders", len(orders))

    b.metric(
        "Available Products",
        sum(p["stock"] > 0 for p in products)
    )

    c.metric(
        "Delivered Orders",
        sum(
            str(o["status"]).lower() == "delivered"
            for o in orders
        )
    )

    d.metric("Account Status", "Verified")

    st.subheader("Your Orders")

    if orders:

        for order in orders:

            with st.container(border=True):

                left, right = st.columns([2, 1])

                left.markdown(
                    f'**Order #{order["order_id"]}**'
                )

                left.caption("Ownership verified")

                status = str(order["status"]).title()

                if status == "Delivered":
                    right.success(status)

                elif status == "Cancelled":
                    right.error(status)

                else:
                    right.info(status)

    else:

        st.info("No orders found.")

    st.subheader("Account Security")

    st.success("Authenticated customer")

    st.caption(
        f"Session inactivity timeout: "
        f"{auth.IDLE_TIMEOUT_SECONDS // 60} minutes"
    )




def customer_dashboard(user):

    from visual_theme import apply_visual_theme
    apply_visual_theme()

    token = st.session_state.access_token

    auth.require_role(token,"customer")

    selected_page = st.session_state.get(
        "zt_customer_page",
        "AI Assistant"
    )

    from customer_workspace import render_customer_page

    if render_customer_page(token,selected_page):
        return

    # zt_chat_assistant
    from secure_workspace import show_secure_workspace
    show_secure_workspace(token,run_request)







# ==========================================
# SAFE CSV EXPORT
# ==========================================

def safe_csv(df):

    export = df.copy()

    def sanitize(value):

        if isinstance(value, str):

            if value.lstrip().startswith(
                ("=", "+", "-", "@")
            ) or value.startswith(
                ("\t", "\r", "\n")
            ):

                return "'" + value

        return value

    for column in export.columns:

        export[column] = export[column].map(
            sanitize
        )

    return export.to_csv(index=False)


# ==========================================
# ADMIN DASHBOARD
# ==========================================

def admin_dashboard(user):

    token = st.session_state.access_token
    auth.require_role(token, "admin")

    page = st.session_state.get(
        "zt_admin_page",
        "Live Agent Communication"
    )

    if page == "Security Dashboard":
        from soc_overview import show_security_overview
        show_security_overview(token)

    elif page == "Attack Testing":
        from threat_lab import show_threat_lab
        show_threat_lab(token)

    elif page == "AI Model Evaluation":
        from analytics_2026 import show_analytics_2026
        show_analytics_2026(token)

    elif page == "Audit Logs":
        from audit_center import show_audit_center
        show_audit_center(token, safe_csv)

    else:
        from live_communication import show_live_communication
        show_live_communication(token, run_request)


# ==========================================
# APPLICATION ENTRY POINT
# ==========================================

user = auth.get_session(
    st.session_state.access_token
)

if user is None:

    st.session_state.access_token = None
    st.session_state.request_result = None

    login_page()

else:

    with st.sidebar:

        st.html('\n<style>\n[data-testid="stSidebar"] [class*="shield"],\n[data-testid="stSidebar"] [class*="logo-icon"],\n[data-testid="stSidebar"] [class*="brand-icon"],\n[data-testid="stSidebar"] [class*="brand-mark"] {\n    background: linear-gradient(140deg,#D4FFEE,#A8F5D8) !important;\n    color: #101B35 !important;\n}\n</style>\n')

        from sidebar_brand import show_brand
        show_brand(user)

        st.divider()

        if user["role"] == "admin":

            st.caption("COMMAND CENTER")

            pages = ['Live Agent Communication', 'Security Dashboard', 'Attack Testing', 'AI Model Evaluation', 'Audit Logs']

            owner = auth.hash_token(st.session_state.access_token)

            if (
                st.session_state.get("zt_portal_owner") != owner
                or st.session_state.get("zt_admin_page") not in pages
            ):
                st.session_state["zt_portal_owner"] = owner
                st.session_state["zt_admin_page"] = pages[0]

            st.radio(
                "Workspace",
                pages,
                key="zt_admin_page",
                label_visibility="collapsed"
            )

        else:

            st.caption("COMMAND CENTER")

            st.caption("Administrator access only")

            st.divider()

            st.caption("SECURITY PROTECTION")

            st.success("Zero-Trust Protection Active")

        st.divider()

        if st.button(
            "Secure Logout",
            key="zt_secure_logout",
            icon=":material/logout:",
            use_container_width=True
        ):

            from live_communication import close_demo

            try:
                close_demo()
            except Exception:
                st.warning("Test session cleanup failed.")
            end_session()

    if user["role"] == "admin":

        admin_dashboard(user)

    elif user["role"] == "customer":

        st.error("Administrator access required.")
        st.stop()

    else:

        st.error("Unauthorized role.")
        st.stop()
