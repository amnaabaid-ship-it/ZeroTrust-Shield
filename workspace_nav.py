import inspect
import streamlit as st

ICONS = {
    "Security Overview": "dashboard",
    "Inventory Management": "inventory_2",
    "Database Management": "database",
    "Audit Logs": "receipt_long",
    "AI Model Evaluation": "analytics",
    "Session Management": "key",
    "Agent Monitoring": "hub",
    "Threat Testing Lab": "science",
    "Access Control": "admin_panel_settings",
    "Overview": "dashboard",
    "AI Assistant": "smart_toy",
    "Product Catalog": "shopping_bag",
    "My Orders": "local_shipping",
    "My Profile": "account_circle"
}

def render_workspace_nav(options, key):

    st.html("""
    <style>

    .stApp section[data-testid="stSidebar"] {
        background: linear-gradient(
            170deg,#17181D,#101114
        ) !important;
        border-right:1px solid #30323A !important;
    }

    .stApp section[data-testid="stSidebar"][aria-expanded="true"] {
        width:240px !important;
        min-width:240px !important;
    }

    section[data-testid="stSidebar"]
    [data-testid="stSidebarUserContent"] {
        padding:1rem !important;
    }

    section[data-testid="stSidebar"]
    [data-testid="stVerticalBlock"] {
        gap:.35rem !important;
    }

    section[data-testid="stSidebar"] h1 {
        font-size:1.45rem !important;
        padding:0 !important;
    }

    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3 {
        font-size:1rem !important;
        padding:0 !important;
    }

    section[data-testid="stSidebar"] hr {
        margin:.65rem 0 !important;
    }

    .stApp section[data-testid="stSidebar"]
    div[data-testid="stButton"] button {
        min-height:39px !important;
        width:100% !important;
        padding:8px 10px !important;
        border:1px solid transparent !important;
        border-radius:7px !important;
        background:transparent !important;
        color:#B5BAC6 !important;
        justify-content:flex-start !important;
        box-shadow:none !important;
        transition:background .15s,border-color .15s;
    }

    .stApp section[data-testid="stSidebar"]
    div[data-testid="stButton"] button p {
        font-size:.83rem !important;
        font-weight:500 !important;
    }

    .stApp section[data-testid="stSidebar"]
    div[data-testid="stButton"] button:hover {
        color:#F2F3F7 !important;
        background:#24272F !important;
        border-color:#383C46 !important;
    }

    .stApp section[data-testid="stSidebar"]
    div[data-testid="stButton"] button[kind="primary"] {
        background:linear-gradient(
            90deg,#A8F5D822,#A8F5D808
        ) !important;
        color:#A8F5D8 !important;
        border:1px solid #C6F65335 !important;
        border-left:3px solid #A8F5D8 !important;
    }

    section[data-testid="stSidebar"]
    [data-testid="stAlert"] {
        padding:4px 8px !important;
    }

    
/* PREMIUM SIDEBAR */

.stApp section[data-testid="stSidebar"] {
    background: #080D20 !important;
    border-right: 1px solid #2C3038 !important;
}

section[data-testid="stSidebar"]
[data-testid="stSidebarUserContent"] {
    padding: .8rem .85rem !important;
}

section[data-testid="stSidebar"]
[data-testid="stVerticalBlock"] {
    gap: .25rem !important;
}

section[data-testid="stSidebar"] h1 {
    font-size: 1.45rem !important;
    line-height: 1.5 !important;
    margin: 0 !important;
    padding: .25rem 0 !important;
}

section[data-testid="stSidebar"] p {
    font-size: .82rem !important;
    line-height: 1.4 !important;
}

section[data-testid="stSidebar"] hr {
    margin: .45rem 0 !important;
}

.stApp section[data-testid="stSidebar"]
div[data-testid="stButton"] button {
    min-height: 34px !important;
    height: auto !important;
    padding: 7px 11px !important;
    display: flex !important;
    justify-content: flex-start !important;
    align-items: center !important;
    text-align: left !important;
    border-radius: 7px !important;
}

.stApp section[data-testid="stSidebar"]
div[data-testid="stButton"] button > div {
    width: 100% !important;
    justify-content: flex-start !important;
    align-items: center !important;
    text-align: left !important;
    gap: 10px !important;
}

.stApp section[data-testid="stSidebar"]
div[data-testid="stButton"] button p {
    font-size: .78rem !important;
    font-weight: 550 !important;
    margin: 0 !important;
    text-align: left !important;
}

.stApp section[data-testid="stSidebar"]
div[data-testid="stButton"] button[kind="primary"] {
    background: #A8F5D816 !important;
    border: 1px solid #A8F5D835 !important;
    border-left: 3px solid #A8F5D8 !important;
    color: #A8F5D8 !important;
}

section[data-testid="stSidebar"]
[data-testid="stAlert"] {
    padding: 3px 8px !important;
    border-radius: 6px !important;
    border: 1px solid #A8F5D822 !important;
    background: #A8F5D80C !important;
}

section[data-testid="stSidebar"]
[data-testid="stAlert"] p {
    font-size: .75rem !important;
    color: #A8F5D8 !important;
}

section[data-testid="stSidebar"]
button:has([data-testid="stMarkdownContainer"]):last-child {
    box-shadow: none !important;
}

</style>
    """)

    current = st.session_state.get(key, options[0])

    if current not in options:
        current = options[0]

    st.session_state[key] = current

    def navigate(page):
        st.session_state[key] = page

    supports_icon = "icon" in inspect.signature(
        st.button
    ).parameters

    for index, page in enumerate(options):

        extra = {}

        if supports_icon:
            extra["icon"] = (
                ":material/" +
                ICONS.get(page, "shield") + ":"
            )

        st.button(
            page,
            key=f"{key}_nav_{index}",
            type="primary" if current == page else "secondary",
            use_container_width=True,
            on_click=navigate,
            args=(page,),
            **extra
        )

    return st.session_state[key]

