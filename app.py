import streamlit as st
import pandas as pd
import plotly.express as px

# 1. إعدادات الصفحة الأساسية
st.set_page_config(
    page_title="Executive Sales BI Dashboard",
    page_icon="📊",
    layout="wide"
)

# 2. دالة تحميل وتنظيف الداتا باستخدام مسار نسبي و @st.cache_data
@st.cache_data
def load_data():
    df = pd.read_csv("data/superstore.csv", encoding="latin1")
    # تنظيف الصفوف الفارغة وضبط الأنواع
    df = df.dropna(subset=["Order Date", "Region", "Category", "Sub-Category", "Segment", "Sales", "Profit"])
    df["Order Date"] = pd.to_datetime(df["Order Date"], format="mixed")
    df["Year-Month"] = df["Order Date"].dt.to_period("M").astype(str)
    for col in ["Region", "Category", "Sub-Category", "Segment"]:
        df[col] = df[col].astype(str)
    return df

df = load_data()

# العنوان الرئيسي
st.title("📊 Executive Sales & Profitability Dashboard")
st.markdown("Interactive Business Intelligence report analyzing revenue, profit margins, and regional performance.")

# 3. الفلاتر الجانبية (At least 3 Sidebar Filters)
st.sidebar.header("🔍 Filter Data")

regions = st.sidebar.multiselect(
    "Select Region(s):",
    options=sorted(df["Region"].unique()),
    default=sorted(df["Region"].unique())
)

categories = st.sidebar.multiselect(
    "Select Category:",
    options=sorted(df["Category"].unique()),
    default=sorted(df["Category"].unique())
)

segments = st.sidebar.multiselect(
    "Select Customer Segment:",
    options=sorted(df["Segment"].unique()),
    default=sorted(df["Segment"].unique())
)

min_date = df["Order Date"].min().date()
max_date = df["Order Date"].max().date()
date_range = st.sidebar.date_input(
    "Select Order Date Range:",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

# تطبيق الفلاتر
if len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = min_date, max_date

filtered_df = df[
    (df["Region"].isin(regions)) &
    (df["Category"].isin(categories)) &
    (df["Segment"].isin(segments)) &
    (df["Order Date"].dt.date >= start_date) &
    (df["Order Date"].dt.date <= end_date)
]

# 4. معالجة الحالة الفارغة (Empty-State Handling)
if filtered_df.empty:
    st.warning("⚠️ No data matches your selected filters. Please adjust your sidebar selections to view insights.")
    st.stop()

# 5. كروت المؤشرات الرئيسية (4 KPI Metric Cards with Deltas)
st.subheader("Key Performance Indicators")

total_sales = filtered_df["Sales"].sum()
total_profit = filtered_df["Profit"].sum()
profit_margin = (total_profit / total_sales * 100) if total_sales > 0 else 0
total_orders = filtered_df["Order ID"].nunique()

overall_margin = (df["Profit"].sum() / df["Sales"].sum()) * 100
margin_delta = profit_margin - overall_margin
avg_order_val = total_sales / total_orders if total_orders > 0 else 0
overall_aov = df["Sales"].sum() / df["Order ID"].nunique()
aov_delta = avg_order_val - overall_aov

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Revenue", f"${total_sales:,.0f}", f"{(total_sales/df['Sales'].sum()*100):.1f}% of Total")
col2.metric("Total Profit", f"${total_profit:,.0f}", f"${(total_profit - (total_sales * overall_margin / 100)):,.0f} vs Avg Margin")
col3.metric("Profit Margin", f"{profit_margin:.1f}%", f"{margin_delta:+.1f}% vs Benchmark")
col4.metric("Total Orders", f"{total_orders:,}", f"${aov_delta:+.1f} Avg Order Value")

# 6. استنتاج تلقائي ذكي (Automated Insight Callout)
top_subcat = filtered_df.groupby("Sub-Category")["Sales"].sum().idxmax()
top_subcat_sales = filtered_df.groupby("Sub-Category")["Sales"].sum().max()
top_region = filtered_df.groupby("Region")["Profit"].sum().idxmax()

st.info(
    f"💡 **Automated Executive Insight:** Under the current selection, **{top_subcat}** is the top-performing "
    f"sub-category generating **${top_subcat_sales:,.0f}** in revenue, while **{top_region}** leads overall regional profitability."
)

st.divider()

# 7. الرسومات البيانية التفاعلية (3+ Interactive Plotly Visuals)
chart_col1, chart_col2 = st.columns(2)

# الرسم الأول: Trend
with chart_col1:
    st.subheader("📈 Monthly Sales & Profit Trend")
    trend_df = filtered_df.groupby("Year-Month")[["Sales", "Profit"]].sum().reset_index()
    fig_trend = px.line(
        trend_df,
        x="Year-Month",
        y=["Sales", "Profit"],
        markers=True,
        labels={"value": "Amount ($)", "Year-Month": "Month", "variable": "Metric"},
        color_discrete_sequence=["#1f77b4", "#2ca02c"]
    )
    fig_trend.update_layout(hovermode="x unified", legend_title_text="")
    st.plotly_chart(fig_trend, use_container_width=True)

# الرسم التاني: Comparison
with chart_col2:
    st.subheader("📊 Sales Comparison by Category & Region")
    comp_df = filtered_df.groupby(["Category", "Region"])["Sales"].sum().reset_index()
    fig_comp = px.bar(
        comp_df,
        x="Category",
        y="Sales",
        color="Region",
        barmode="group",
        labels={"Sales": "Total Sales ($)"},
        text_auto=".2s"
    )
    st.plotly_chart(fig_comp, use_container_width=True)

# الرسم التالت: Relationship / Drilldown
st.subheader("🔍 Profitability & Revenue Drilldown (Category → Sub-Category)")
drill_df = filtered_df.groupby(["Category", "Sub-Category"])[["Sales", "Profit"]].sum().reset_index()
fig_drill = px.treemap(
    drill_df,
    path=[px.Constant("All Categories"), "Category", "Sub-Category"],
    values="Sales",
    color="Profit",
    color_continuous_scale="RdYlGn",
    color_continuous_midpoint=0
)
fig_drill.update_traces(textinfo="label+value+percent parent")
st.plotly_chart(fig_drill, use_container_width=True)

st.divider()

# 8. جدول البيانات المفلترة وزرار التحميل
with st.expander("📋 View Filtered Data & Export CSV"):
    st.dataframe(filtered_df.head(100), use_container_width=True)
    csv_data = filtered_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Download Filtered Data as CSV",
        data=csv_data,
        file_name="filtered_sales_report.csv",
        mime="text/csv"
    )
    