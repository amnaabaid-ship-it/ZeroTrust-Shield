import streamlit as st
import pandas as pd

from contextlib import closing

import secure_access as auth
import project_store as store


def get_customer_products(token):

    auth.require_role(token, "customer")

    with closing(store.connect()) as conn:

        rows = conn.execute("""
            SELECT product_id, name, stock, price
            FROM products
            ORDER BY name
        """).fetchall()

        products = [dict(row) for row in rows]

    auth.require_role(token, "customer")

    return products


def show_product_catalog(token):

    try:

        products = get_customer_products(token)

    except PermissionError:

        st.error("Customer authorization required.")
        return

    st.subheader("Product Catalog")

    st.caption(
        "Browse products and check live inventory availability."
    )

    a, b, c = st.columns(3)

    a.metric("Total Products", len(products))

    b.metric(
        "In Stock",
        sum(p["stock"] > 0 for p in products)
    )

    c.metric(
        "Out of Stock",
        sum(p["stock"] <= 0 for p in products)
    )

    st.button(
        "Refresh Products",
        key="refresh_customer_products"
    )

    left, right = st.columns(2)

    search = left.text_input(
        "Search Products",
        placeholder="Search by product name",
        key="catalog_search"
    )

    availability = right.selectbox(
        "Availability",
        ["All Products", "In Stock", "Out of Stock"],
        key="catalog_availability"
    )

    filtered = []

    for product in products:

        if search.lower().strip() not in product["name"].lower():
            continue

        if availability == "In Stock" and product["stock"] <= 0:
            continue

        if availability == "Out of Stock" and product["stock"] > 0:
            continue

        filtered.append(product)

    st.caption(f"Showing {len(filtered)} products")

    if not filtered:

        st.info("No matching products found.")
        return

    columns = st.columns(3)

    for index, product in enumerate(filtered):

        with columns[index % 3]:

            with st.container(border=True):

                st.subheader(product["name"].title())

                st.metric(
                    "Price",
                    f'PKR {product["price"]:,}'
                )

                st.write(
                    f'Available quantity: {product["stock"]}'
                )

                if product["stock"] > 0:

                    st.success("IN STOCK")

                else:

                    st.error("OUT OF STOCK")

    st.caption(
        "Product information is retrieved from the "
        "SQLite inventory database. Customers have read-only access."
    )

