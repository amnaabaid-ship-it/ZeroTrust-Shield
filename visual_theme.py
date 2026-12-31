
import streamlit as st

def apply_visual_theme():

    st.html("""
    <style>

    .stApp {
        background:
            radial-gradient(
                ellipse at 100% 0%,
                #202B50 0%, transparent 35%
            ),
            radial-gradient(
                ellipse at 0% 100%,
                #132B40 0%, transparent 28%
            ),
            #080D20 !important;
        color:#F5F7FF !important;
    }

    .stApp .block-container {
        max-width:1600px !important;
        padding:1.5rem 1.8rem !important;
    }

    .stApp [data-testid="stVerticalBlock"] {
        gap:.85rem;
    }

    /* SIDEBAR */

    .stApp [data-testid="stSidebar"] {
        background:#101B35 !important;
        border-right:1px solid #344873 !important;
    }

    .stApp [data-testid="stSidebar"] label {
        border-radius:7px !important;
        padding:7px 9px !important;
    }

    .stApp [data-testid="stSidebar"] label:hover {
        background:#203359 !important;
    }

    .stApp [data-testid="stSidebar"] label:has(input:checked) {
        background:#B0AEF518 !important;
        border-left:3px solid #A8F5D8 !important;
    }

    /* HEADINGS */

    .stApp h1,
    .stApp h2,
    .stApp h3 {
        color:#F5F7FF !important;
        letter-spacing:-.5px;
    }

    .stApp h1 {
        font-size:1.85rem !important;
    }

    .stApp h2 {
        font-size:1.3rem !important;
    }

    .stApp h3 {
        font-size:1.1rem !important;
    }

    /* SHARED PAGE HEADERS */

    .stApp .id-head,
    .stApp .ac-head,
    .stApp .cc-head {
        background:linear-gradient(
            115deg,#203359,#101B35
        ) !important;
        padding:14px 18px !important;
        border:1px solid #344873 !important;
        border-radius:10px !important;
    }

    .stApp .id-title,
    .stApp .ac-title,
    .stApp .cc-heading {
        font-size:26px !important;
        line-height:1.25 !important;
        margin:4px 0 !important;
    }

    .stApp .id-caption,
    .stApp .ac-caption,
    .stApp .cc-caption {
        color:#B8C6DF !important;
        font-size:12px !important;
    }

    /* CARDS */

    .stApp .id-card,
    .stApp .ac-card,
    .stApp .cc-card,
    .stApp .db-panel {
        background:linear-gradient(
            145deg,#162544,#101B35
        ) !important;
        padding:14px !important;
        border-radius:10px !important;
        box-shadow:none !important;
    }

    .stApp .id-value,
    .stApp .ac-value,
    .stApp .cc-stat-value {
        font-size:25px !important;
        margin-top:4px !important;
    }

    .stApp .cc-stat-icon {
        width:30px !important;
        height:30px !important;
        font-size:16px !important;
        margin-bottom:6px !important;
    }

    .stApp .cc-title {
        font-size:17px !important;
    }

    .stApp .cc-grid,
    .stApp .id-grid,
    .stApp .ac-grid {
        gap:10px !important;
    }

    .stApp .db-check {
        padding:9px 0 !important;
    }

    /* STREAMLIT COMPONENTS */

    .stApp [data-testid="stMetric"] {
        background:#162544 !important;
        border:1px solid #344873 !important;
        border-radius:10px !important;
        padding:12px !important;
    }

    .stApp [data-testid="stMetricValue"] {
        font-weight:750 !important;
        letter-spacing:-.8px !important;
    }

    .stApp [data-testid="stMetricLabel"] {
        color:#B8C6DF !important;
    }

    .stApp [data-testid="stVerticalBlockBorderWrapper"] {
        background:#101B35 !important;
        border-color:#344873 !important;
        border-radius:10px !important;
    }

    /* BUTTONS */

    .stApp .stButton button,
    .stApp .stDownloadButton button,
    .stApp .stFormSubmitButton button {
        background:#203359 !important;
        color:#F5F7FF !important;
        border:1px solid #344873 !important;
        border-radius:7px !important;
        min-height:36px !important;
    }

    .stApp .stButton button:hover,
    .stApp .stDownloadButton button:hover,
    .stApp .stFormSubmitButton button:hover {
        border-color:#A8F5D8 !important;
    }

    .stApp button[kind="primary"],
    .stApp button[kind="primaryFormSubmit"] {
        background:#A8F5D8 !important;
        color:#080D20 !important;
        font-weight:750 !important;
    }

    .stApp .st-key-admin_terminate_session button {
        background:#FF718B15 !important;
        color:#FF718B !important;
        border-color:#FF718B50 !important;
    }

    /* INPUTS */

    .stApp [data-baseweb="input"],
    .stApp [data-baseweb="select"],
    .stApp [data-baseweb="textarea"] {
        background:#162544 !important;
        border-color:#344873 !important;
        border-radius:7px !important;
    }

    .stApp [data-baseweb="input"] input,
    .stApp [data-baseweb="textarea"] textarea {
        background:transparent !important;
        color:#F5F7FF !important;
    }

    .stApp [data-baseweb="tab-list"] {
        gap:12px !important;
    }

    .stApp [role="tab"][aria-selected="true"] {
        color:#A8F5D8 !important;
    }

    .stApp [data-testid="stExpander"] details {
        background:#101B35 !important;
        border-color:#344873 !important;
        border-radius:8px !important;
    }

    .stApp [data-testid="stHeader"] {
        background:transparent !important;
    }

    .stApp hr {
        border-color:#344873 !important;
        margin:12px 0 !important;
    }

    @media(max-width:700px) {
        .stApp .block-container {
            padding:1rem !important;
        }
    }

    </style>
    """)


# FINAL_COMPACT_OVERRIDE

_base_theme = apply_visual_theme

def apply_visual_theme():
    _base_theme()

    st.html("""
    <style>

    .stApp .block-container {
        padding:1rem 1.5rem !important;
    }

    .stApp [data-testid="stVerticalBlock"] {
        gap:0.55rem !important;
    }

    .stApp .block-container .id-head,
    .stApp .block-container .ac-head,
    .stApp .block-container .cc-head {
        padding:10px 16px !important;
        min-height:0 !important;
        background:#101B35 !important;
        border:1px solid #344873 !important;
    }

    .stApp .block-container .id-title,
    .stApp .block-container .ac-title,
    .stApp .block-container .cc-heading {
        font-size:23px !important;
        margin:3px 0 !important;
    }

    .stApp .block-container .id-card,
    .stApp .block-container .cc-stat,
    .stApp .block-container .ac-card {
        padding:10px 14px !important;
        min-height:0 !important;
        height:auto !important;
        background:#162544 !important;
    }

    .stApp .block-container .id-value,
    .stApp .block-container .cc-stat-value,
    .stApp .block-container .ac-value {
        font-size:24px !important;
        margin:3px 0 !important;
    }

    .stApp .block-container .cc-stat-icon {
        width:26px !important;
        height:26px !important;
        margin-bottom:4px !important;
    }

    .stApp .block-container .db-check {
        padding:6px 0 !important;
    }

    .stApp .block-container .cc-row {
        padding:7px 0 !important;
    }

    .stApp .block-container .cc-event {
        padding:8px 0 !important;
    }

    .stApp .block-container .cc-ring {
        width:130px !important;
        height:130px !important;
        margin:12px auto !important;
    }

    .stApp .block-container h2 {
        font-size:20px !important;
        padding:5px 0 !important;
    }

    .stApp {
        background:#080D20 !important;
    }

    .stApp [data-testid="stSidebar"] {
        background:#101B35 !important;
    }

    </style>
    """)
