
import streamlit as st

from html import escape
import secure_access as auth

from customer_catalog import get_customer_products
from customer_orders import get_customer_orders
from customer_profile import get_customer_profile
from order_details import show_order_details

from identity_ui import (
    header, metrics, policy,
    LIME, VIOLET, RED, GOLD
)


CSS = '''
<style>

.cw-panel {
    background:linear-gradient(145deg,#162544,#101B35);
    border:1px solid #344873;
    border-radius:12px;
    padding:17px;
}

.cw-grid {
    display:grid;
    grid-template-columns:repeat(3,minmax(0,1fr));
    gap:13px;
}

.cw-product {
    background:linear-gradient(145deg,#162544,#101B35);
    border:1px solid #344873;
    border-radius:12px;
    padding:17px;
    min-width:0;
    transition:transform .2s,border-color .2s;
}

.cw-product:hover {
    transform:translateY(-3px);
    border-color:#B0AEF5;
}

.cw-art {
    position:relative;
    height:100px;
    display:grid;
    place-items:center;
    background:radial-gradient(
        ellipse,#B0AEF520,transparent 75%
    );
    margin-bottom:12px;
}

.cw-icon {
    position:relative;
    color:#B0AEF5;
    display:block;
    box-sizing:border-box;
}

.cw-laptop {
    width:76px;
    height:48px;
    border:3px solid currentColor;
    border-radius:5px;
}

.cw-laptop::after {
    content:"";
    position:absolute;
    bottom:-10px;
    left:-11px;
    width:92px;
    height:5px;
    background:currentColor;
    border-radius:0 0 8px 8px;
}

.cw-smartphone {
    width:37px;
    height:65px;
    border:3px solid currentColor;
    border-radius:8px;
}

.cw-smartphone::after {
    content:"";
    position:absolute;
    width:13px;
    height:3px;
    background:currentColor;
    bottom:5px;
    left:9px;
    border-radius:3px;
}

.cw-monitor {
    width:80px;
    height:48px;
    border:3px solid currentColor;
    border-radius:4px;
}

.cw-monitor::before {
    content:"";
    position:absolute;
    bottom:-15px;
    left:34px;
    width:5px;
    height:12px;
    background:currentColor;
}

.cw-monitor::after {
    content:"";
    position:absolute;
    bottom:-17px;
    left:21px;
    width:31px;
    height:4px;
    background:currentColor;
}

.cw-keyboard {
    width:90px;
    height:41px;
    border:3px solid currentColor;
    border-radius:6px;
    background-image:
        radial-gradient(#B0AEF5 2px,transparent 3px);
    background-size:11px 11px;
}

.cw-headphones {
    width:62px;
    height:57px;
    border:4px solid currentColor;
    border-bottom:0;
    border-radius:34px 34px 0 0;
}

.cw-headphones::before,
.cw-headphones::after {
    content:"";
    position:absolute;
    bottom:-3px;
    width:15px;
    height:28px;
    background:currentColor;
    border-radius:5px;
}

.cw-headphones::before {left:-6px}
.cw-headphones::after {right:-6px}

.cw-mouse {
    width:39px;
    height:60px;
    border:3px solid currentColor;
    border-radius:22px;
}

.cw-mouse::after {
    content:"";
    position:absolute;
    width:3px;
    height:19px;
    background:currentColor;
    top:0;
    left:15px;
}

.cw-generic {
    width:45px;
    height:45px;
    border:3px solid currentColor;
    border-radius:9px;
    transform:rotate(45deg);
}

.cw-name {
    color:#F5F7FF;
    font-size:18px;
    font-weight:750;
    overflow-wrap:anywhere;
}

.cw-caption {
    color:#B8C6DF;
    font-size:12px;
}

.cw-price {
    color:#A8F5D8;
    font-size:23px;
    font-weight:800;
    margin:10px 0;
}

.cw-footer {
    display:flex;
    justify-content:space-between;
    align-items:center;
    flex-wrap:wrap;
    gap:8px;
    border-top:1px solid #344873;
    padding-top:12px;
    margin-top:12px;
}

.cw-status {
    color:var(--accent);
    background:color-mix(
        in srgb,var(--accent) 12%,transparent
    );
    padding:6px 9px;
    font-size:10px;
    font-weight:800;
    border-radius:5px;
}

.cw-order {
    display:flex;
    justify-content:space-between;
    align-items:center;
    gap:12px;
    background:#162544;
    border:1px solid #344873;
    border-left:3px solid var(--accent);
    border-radius:9px;
    padding:15px;
    margin-bottom:9px;
}

.cw-profile {
    display:flex;
    align-items:center;
    gap:17px;
    background:linear-gradient(110deg,#203359,#101B35);
    border:1px solid #344873;
    padding:22px;
    border-radius:12px;
}

.cw-avatar {
    height:65px;
    width:65px;
    flex-shrink:0;
    display:grid;
    place-items:center;
    color:#B0AEF5;
    background:#B0AEF520;
    border:1px solid #B0AEF545;
    border-radius:14px;
    font-size:30px;
    font-weight:800;
}

.cw-detail {
    display:flex;
    justify-content:space-between;
    align-items:center;
    gap:12px;
    padding:14px 0;
    border-bottom:1px solid #344873;
    font-size:13px;
    color:#D3D6E0;
    overflow-wrap:anywhere;
}

.cw-detail:last-child {
    border-bottom:0;
}

.cw-security {
    padding:11px 13px;
    margin-bottom:8px;
    background:#A8F5D808;
    border:1px solid #A8F5D825;
    border-radius:8px;
    font-size:12px;
    color:#D5E5B6;
}

@media(max-width:850px) {
    .cw-grid {
        grid-template-columns:repeat(2,minmax(0,1fr));
    }
}

@media(max-width:500px) {
    .cw-grid {grid-template-columns:1fr}
}

@media(prefers-reduced-motion:reduce) {
    .cw-product {transition:none}
    .cw-product:hover {transform:none}
}

</style>
'''


def safe(value):
    return escape(str(value))


def status_color(status):

    colors = {
        "delivered":LIME,
        "shipped":VIOLET,
        "processing":GOLD,
        "pending":GOLD,
        "cancelled":RED
    }

    return colors.get(
        str(status).lower(),
        "#B8C6DF"
    )


def status_badge(status):

    color = status_color(status)

    return (
        f'<span class="cw-status" style="--accent:{color}">'
        f'{safe(str(status).upper())}</span>'
    )


def security_row(label):

    return (
        '<div class="cw-security">'
        '<span style="color:#A8F5D8">&#10003;</span> '
        + safe(label) +
        '</div>'
    )


def detail_row(label,value):

    return f'''
    <div class="cw-detail">
        <span>{safe(label)}</span>
        <strong>{safe(value)}</strong>
    </div>
    '''


def order_card(order):

    color = status_color(order["status"])

    return f'''
    <div class="cw-order" style="--accent:{color}">
        <div>
            <div class="cw-name">
                Order #{safe(order["order_id"])}
            </div>
            <div class="cw-caption">
                Ownership verified
            </div>
        </div>
        {status_badge(order["status"])}
    </div>
    '''


def navigate(page):

    st.session_state["zt_customer_page"] = page


def show_overview(token):

    auth.require_role(token,"customer")

    profile = get_customer_profile(token)
    products = get_customer_products(token)
    orders = get_customer_orders(token)

    auth.require_role(token,"customer")

    header(
        "ZERO TRUST / CUSTOMER WORKSPACE",
        "Welcome, "+profile["username"].title(),
        "Your protected shopping and AI assistance workspace"
    )

    st.html(CSS)

    delivered = sum(
        str(o["status"]).lower()=="delivered"
        for o in orders
    )

    available = sum(
        p["stock"]>0 for p in products
    )

    metrics([
        ("My Orders",len(orders),VIOLET),
        ("Available Products",available,LIME),
        ("Delivered Orders",delivered,GOLD)
    ])

    st.subheader("Quick Access")

    a,b,c = st.columns(3)

    a.button(
        "AI Assistant",
        icon=":material/smart_toy:",
        key="cw_open_ai",
        on_click=navigate,
        args=("AI Assistant",),
        use_container_width=True
    )

    b.button(
        "Browse Products",
        icon=":material/shopping_bag:",
        key="cw_open_catalog",
        on_click=navigate,
        args=("Product Catalog",),
        use_container_width=True
    )

    c.button(
        "View My Orders",
        icon=":material/package_2:",
        key="cw_open_orders",
        on_click=navigate,
        args=("My Orders",),
        use_container_width=True
    )

    left,right = st.columns([1.3,1])

    with left:
        with st.container(border=True):

            st.markdown("**Your Orders**")
            st.caption("Verified personal order records")

            if orders:

                for order in orders:
                    st.html(order_card(order))

            else:
                st.info("No orders associated with your account.")

    with right:
        with st.container(border=True):

            st.markdown("**Account Protection**")

            st.html(
                security_row("Customer identity authenticated")
            )

            st.caption("Configured security controls")

            for label in [
                "Role-based access control",
                "Order ownership verification",
                "Session expiration and revocation",
                "Response verification"
            ]:
                st.html(security_row(label))

            st.caption(
                f'Inactivity timeout: '
                f'{auth.IDLE_TIMEOUT_SECONDS//60} minutes'
            )

    st.caption(
        "Personalized information retrieved through "
        "authenticated customer access."
    )


def product_card(product):

    name = str(product["name"])
    stock = int(product["stock"])
    price = int(product["price"])

    icon = {
        "laptop":"laptop",
        "smartphone":"smartphone",
        "monitor":"monitor",
        "keyboard":"keyboard",
        "headphones":"headphones",
        "mouse":"mouse"
    }.get(name.lower(),"generic")

    color = LIME if stock>0 else RED
    status = "IN STOCK" if stock>0 else "OUT OF STOCK"

    return f'''
    <div class="cw-product">

        <div class="cw-art">
            <span class="cw-icon cw-{icon}"></span>
        </div>

        <div class="cw-caption">PRODUCT RESOURCE</div>

        <div class="cw-name">
            {safe(name.title())}
        </div>

        <div class="cw-price">
            PKR {price:,}
        </div>

        <div class="cw-footer">
            <span class="cw-caption">
                {stock:,} units available
            </span>
            <span class="cw-status" style="--accent:{color}">
                {status}
            </span>
        </div>

    </div>
    '''


def show_catalog(token):

    products = get_customer_products(token)

    header(
        "ZERO TRUST / PRODUCT DISCOVERY",
        "Product Catalog",
        "Browse verified inventory resources and current availability"
    )

    st.html(CSS)

    available = sum(
        p["stock"]>0 for p in products
    )

    metrics([
        ("Total Products",len(products),VIOLET),
        ("In Stock",available,LIME),
        ("Out of Stock",len(products)-available,RED)
    ])

    left,right = st.columns([2,1])

    search = left.text_input(
        "Search Products",
        placeholder="Find a product...",
        key="cw_catalog_search"
    )

    availability = right.selectbox(
        "Availability",
        ["All Products","In Stock","Out of Stock"],
        key="cw_catalog_availability"
    )

    st.button(
        "Refresh Inventory",
        icon=":material/refresh:",
        key="cw_refresh_catalog"
    )

    filtered = []

    for p in products:

        if search.casefold().strip() not in str(p["name"]).casefold():
            continue

        if availability=="In Stock" and p["stock"]<=0:
            continue

        if availability=="Out of Stock" and p["stock"]>0:
            continue

        filtered.append(p)

    st.caption(
        f"Showing {len(filtered)} of {len(products)} products"
    )

    if filtered:

        st.html(
            '<div class="cw-grid">' +
            "".join(product_card(p) for p in filtered) +
            '</div>'
        )

    else:
        st.info("No matching products found.")

    st.caption(
        "Current SQLite inventory records. "
        "Customer access is read-only."
    )


def show_orders(token):

    orders = get_customer_orders(token)

    header(
        "ZERO TRUST / ORDER INTELLIGENCE",
        "My Orders",
        "Protected access to your personal purchases"
    )

    st.html(CSS)

    delivered = sum(
        str(o["status"]).lower()=="delivered"
        for o in orders
    )

    cancelled = sum(
        str(o["status"]).lower()=="cancelled"
        for o in orders
    )

    metrics([
        ("My Orders",len(orders),VIOLET),
        ("Delivered",delivered,LIME),
        ("Cancelled",cancelled,RED)
    ])

    st.button(
        "Refresh Orders",
        icon=":material/refresh:",
        key="cw_refresh_orders"
    )

    if not orders:
        st.info("No orders associated with your account.")
        return

    statuses = sorted({
        str(o["status"]).title()
        for o in orders
    })

    selected = st.selectbox(
        "Filter Orders",
        ["All Orders"]+statuses,
        key="cw_order_filter"
    )

    filtered = [
        o for o in orders
        if selected=="All Orders"
        or str(o["status"]).title()==selected
    ]

    st.caption(
        f"Showing {len(filtered)} verified orders"
    )

    if not filtered:
        st.info("No matching orders.")

    for order in filtered:

        auth.require_role(token,"customer")

        with st.container(border=True):

            st.html(order_card(order))

            with st.expander("Purchased Items & Order Details"):

                show_order_details(
                    token,
                    order["order_id"]
                )

    st.caption(
        "Order statuses are stored database records. "
        "Use the AI Assistant for courier tracking."
    )

    st.button(
        "Open AI Assistant",
        icon=":material/smart_toy:",
        key="cw_orders_ai",
        on_click=navigate,
        args=("AI Assistant",)
    )


def show_profile(token):

    profile = get_customer_profile(token)

    header(
        "ZERO TRUST / PERSONAL IDENTITY",
        "My Profile",
        "Verified account information and security policies"
    )

    st.html(CSS)

    username = str(profile["username"])

    st.html(f'''
    <div class="cw-profile">
        <div class="cw-avatar">
            {safe(username[:1].upper())}
        </div>
        <div>
            <div class="cw-name">
                {safe(username.title())}
            </div>
            <div class="cw-caption">
                Registered Customer
            </div>
            <div style="
                color:#A8F5D8;
                font-size:11px;
                margin-top:8px
            ">
                &#9679; AUTHENTICATED IDENTITY
            </div>
        </div>
    </div>
    ''')

    metrics([
        ("Account Role",profile["role"].title(),VIOLET),
        ("My Orders",profile["total_orders"],LIME),
        ("Failed Login Attempts",profile["failed_attempts"],GOLD)
    ])

    left,right = st.columns(2)

    with left:
        with st.container(border=True):

            st.markdown("**Account Information**")

            rows = [
                ("Username",username),
                ("Account Role",profile["role"].title()),
                ("Authentication","Verified"),
                ("Session Status","Authenticated"),
                (
                    "Inactivity Timeout",
                    f"{auth.IDLE_TIMEOUT_SECONDS//60} minutes"
                ),
                (
                    "Session Lifetime",
                    f"{auth.SESSION_SECONDS//60} minutes"
                )
            ]

            st.html(
                '<div class="cw-panel">' +
                "".join(detail_row(k,v) for k,v in rows) +
                '</div>'
            )

    with right:
        with st.container(border=True):

            st.markdown("**Configured Security Protection**")

            for label in [
                "Secure password hashing",
                "Role-based access control",
                "Order ownership verification",
                "Session expiration and revocation",
                "Brute-force protection"
            ]:
                st.html(security_row(label))

    st.subheader("Account Privacy")

    policy(
        "Protected Personal Information",
        "Passwords, password hashes and session tokens "
        "are excluded from the profile."
    )

    st.caption(
        "Read-only customer profile. "
        "No sensitive credentials are displayed."
    )


def render_customer_page(token,page):

    auth.require_role(token,"customer")

    pages = {
        "Overview":show_overview,
        "Product Catalog":show_catalog,
        "My Orders":show_orders,
        "My Profile":show_profile
    }

    handler = pages.get(page)

    if handler is None:
        return False

    try:
        handler(token)
    except PermissionError:
        st.error("Customer authorization required.")

    return True
