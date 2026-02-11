# ============================================================
# PROCUREMENT ANALYTICS DASHBOARD (STREAMLIT + SNOWFLAKE)
# Production-Ready | GitHub + Streamlit Cloud Deploy
# Database: PROCUREMENT_DB
# Base Table: SILVER.PROCUREMENT_CLEAN
# ============================================================

import streamlit as st
import pandas as pd
import snowflake.connector

# ------------------------------------------------------------
# PAGE CONFIG
# ------------------------------------------------------------
st.set_page_config(
    page_title="Procurement Analytics Dashboard",
    layout="wide"
)

st.title("📦 Procurement Analytics Dashboard")
st.markdown("Enterprise Procurement Analytics | Snowflake + Streamlit")

# ------------------------------------------------------------
# SNOWFLAKE CONNECTION
# ------------------------------------------------------------
@st.cache_resource
def get_connection():
    return snowflake.connector.connect(
        user=st.secrets["snowflake"]["user"],
        password=st.secrets["snowflake"]["password"],
        account=st.secrets["snowflake"]["account"],
        warehouse=st.secrets["snowflake"]["warehouse"],
        database=st.secrets["snowflake"]["database"],
        schema=st.secrets["snowflake"]["schema"],
        role=st.secrets["snowflake"]["role"]
    )

@st.cache_data(ttl=600)
def load_data(query: str) -> pd.DataFrame:
    conn = get_connection()
    return pd.read_sql(query, conn)

# ------------------------------------------------------------
# SAFE SQL LIST HELPER
# ------------------------------------------------------------
def sql_list(values):
    return ",".join(
        ["'" + str(v).replace("'", "''") + "'" for v in values]
    )

# ============================================================
# SIDEBAR FILTERS
# ============================================================

st.sidebar.header("🔎 Filter Controls")

@st.cache_data(ttl=600)
def load_filter_values():
    return load_data("""
        SELECT DISTINCT
            year_num,
            month_num,
            vendor_name,
            city,
            category
        FROM PROCUREMENT_DB.SILVER.PROCUREMENT_CLEAN
    """)

filter_df = load_filter_values()

# Year & Month
year_options = sorted(filter_df["YEAR_NUM"].dropna().unique())
month_options = sorted(filter_df["MONTH_NUM"].dropna().unique())

selected_years = st.sidebar.multiselect("Year", year_options, default=year_options)
selected_months = st.sidebar.multiselect("Month", month_options, default=month_options)

# Vendor
vendor_options = sorted(filter_df["VENDOR_NAME"].dropna().unique())
selected_vendors = st.sidebar.multiselect("Vendor", vendor_options)

# City
city_options = sorted(filter_df["CITY"].dropna().unique())
selected_cities = st.sidebar.multiselect("City", city_options)

# Category
category_options = sorted(filter_df["CATEGORY"].dropna().unique())
selected_categories = st.sidebar.multiselect("Category", category_options)

# ============================================================
# BUILD WHERE CLAUSE
# ============================================================

conditions = []

if selected_years:
    conditions.append(f"year_num IN ({','.join(map(str, selected_years))})")

if selected_months:
    conditions.append(f"month_num IN ({','.join(map(str, selected_months))})")

if selected_vendors:
    conditions.append(f"vendor_name IN ({sql_list(selected_vendors)})")

if selected_cities:
    conditions.append(f"city IN ({sql_list(selected_cities)})")

if selected_categories:
    conditions.append(f"category IN ({sql_list(selected_categories)})")

where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

# ============================================================
# LOAD FILTERED DATA
# ============================================================

filtered_df = load_data(f"""
    SELECT *
    FROM PROCUREMENT_DB.SILVER.PROCUREMENT_CLEAN
    {where_clause}
""")

# ============================================================
# KPI SECTION
# ============================================================

st.subheader("📊 Executive KPIs")

if filtered_df.empty:
    st.warning("No data found for selected filters.")
else:
    col1, col2, col3, col4 = st.columns(4)

    col1.metric("💰 Total Spend", f"{filtered_df['NET_AMOUNT'].sum():,.2f}")
    col2.metric("🏢 Total Vendors", filtered_df["VENDOR_ID"].nunique())
    col3.metric("🌍 Total Cities", filtered_df["CITY"].nunique())
    col4.metric("📉 Avg Discount %", f"{filtered_df['DISCOUNT_PCT'].mean():.2f}")

st.divider()

# ============================================================
# MONTHLY SPEND TREND
# ============================================================

st.subheader("📅 Monthly Spend Trend")

if not filtered_df.empty:
    trend_df = (
        filtered_df.groupby(["YEAR_NUM", "MONTH_NUM"])["NET_AMOUNT"]
        .sum()
        .reset_index()
        .sort_values(["YEAR_NUM", "MONTH_NUM"])
    )

    trend_df["YEAR_MONTH"] = (
        trend_df["YEAR_NUM"].astype(str) + "-" +
        trend_df["MONTH_NUM"].astype(str).str.zfill(2)
    )

    st.line_chart(trend_df.set_index("YEAR_MONTH")["NET_AMOUNT"])

st.divider()

# ============================================================
# TOP VENDORS
# ============================================================

st.subheader("🏢 Top Vendors by Spend")

if not filtered_df.empty:
    vendor_spend = (
        filtered_df.groupby("VENDOR_NAME")["NET_AMOUNT"]
        .sum()
        .sort_values(ascending=False)
        .head(15)
    )

    st.bar_chart(vendor_spend)

st.divider()

# ============================================================
# TOP CITIES
# ============================================================

st.subheader("🏙 Top Cities by Spend")

if not filtered_df.empty:
    city_spend = (
        filtered_df.groupby("CITY")["NET_AMOUNT"]
        .sum()
        .sort_values(ascending=False)
        .head(15)
    )

    st.bar_chart(city_spend)

st.divider()

# ============================================================
# CATEGORY SPEND
# ============================================================

st.subheader("📦 Category Spend")

if not filtered_df.empty:
    category_spend = (
        filtered_df.groupby("CATEGORY")["NET_AMOUNT"]
        .sum()
        .sort_values(ascending=False)
    )

    st.bar_chart(category_spend)

st.divider()

# ============================================================
# DISCOUNT EFFECTIVENESS
# ============================================================

st.subheader("🎯 Discount Effectiveness")

if not filtered_df.empty:
    discount_df = (
        filtered_df.groupby("VENDOR_NAME")
        .agg(
            AVG_DISCOUNT=("DISCOUNT_PCT", "mean"),
            TOTAL_DISCOUNT=("DISCOUNT_AMOUNT", "sum")
        )
        .reset_index()
        .sort_values("TOTAL_DISCOUNT", ascending=False)
        .head(20)
    )

    discount_df["AVG_DISCOUNT"] = discount_df["AVG_DISCOUNT"].round(2)
    discount_df["TOTAL_DISCOUNT"] = discount_df["TOTAL_DISCOUNT"].round(2)

    st.dataframe(discount_df, use_container_width=True)

st.divider()

# ============================================================
# DETAILED RECORDS
# ============================================================

st.subheader("📌 Detailed Records (Top 200)")

if not filtered_df.empty:
    st.dataframe(filtered_df.head(200), use_container_width=True)

st.caption("✅ Built with Streamlit + Snowflake | Production-Ready Procurement Dashboard")
