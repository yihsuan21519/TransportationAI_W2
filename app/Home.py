import sys
from pathlib import Path

PROJECT_ROOT = Path.cwd().parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

# ==========================================================
# Smart Logistics AI Dashboard
# ==========================================================

import streamlit as st
import pandas as pd

from src.otd import *
from src.warehouse import *
from src.supplier import *
from src.supplier_plot import *

# ----------------------------------------------------------
# Page Config
# ----------------------------------------------------------

st.set_page_config(
    page_title="Smart Logistics AI",
    page_icon="🚚",
    layout="wide"
)

# ----------------------------------------------------------
# Load Data
# ----------------------------------------------------------

@st.cache_data
def load_data():

    df = load_otd_data("../data/raw/配送紀錄_202509.csv")
    df = preprocess_otd(df)

    return df

df = load_data()

# ----------------------------------------------------------
# Warehouse Data
# ----------------------------------------------------------

@st.cache_data
def load_warehouse():

    df = load_warehouse_data(
        "../data/raw/SKU_出貨明細_202509.csv"
    )

    abc = abc_analysis(df)

    abc_summary = get_abc_summary(abc)

    warehouse, layout_grid = build_optimized_layout(
        abc
    )

    return (
        df,
        abc,
        abc_summary,
        warehouse,
        layout_grid
    )

warehouse_df, abc, abc_summary, warehouse, layout_grid = load_warehouse()

warehouse_before, layout_before = build_current_layout(abc)

warehouse_after, layout_after = build_optimized_layout(abc)

improvement = warehouse_improvement(
    warehouse_before,
    warehouse_after
)

# ==========================================================
# Supplier Data
# ==========================================================
@st.cache_data
def load_supplier():

    supplier_full, supplier_summary = build_supplier_dataset(
        "../data/raw"
    )

    return supplier_full, supplier_summary


supplier_full, supplier_summary = load_supplier()

# ----------------------------------------------------------
# Sidebar
# ----------------------------------------------------------

st.sidebar.title("🚚 Smart Logistics AI")

page = st.sidebar.radio(

    "Navigation",

    [
        "案例A: WMS倉儲管理",
        "案例B: TMS運輸監控",
        "案例C: 供應商評估",

        "🚚 OTD Analysis",

        "💰 ROI Simulation",

        "📍 Interactive Delivery Map",

        "📦 Warehouse",

        "🏭 Supplier",

        "ℹ️ About"

    ]

)

st.sidebar.divider()

st.sidebar.markdown("## 📈 Scenario Setting")

optimistic_route = st.sidebar.selectbox(
    "Optimistic Route",
    sorted(df["路線代碼"].unique()),
    index=2
)

optimistic_target = st.sidebar.slider(
    "Optimistic Target",
    70,
    99,
    90
)

expected_route = st.sidebar.selectbox(
    "Expected Route",
    sorted(df["路線代碼"].unique()),
    index=2
)

expected_target = st.sidebar.slider(
    "Expected Target",
    70,
    99,
    80
)

pessimistic_route = st.sidebar.selectbox(
    "Pessimistic Route",
    sorted(df["路線代碼"].unique()),
    index=2
)

pessimistic_target = st.sidebar.slider(
    "Pessimistic Target",
    30,
    95,
    60
)

st.sidebar.divider()

st.sidebar.markdown("## ⚙ ROI Assumption")

customer_service = st.sidebar.slider(
    "Customer Service",
    0,
    100,
    30
)

redelivery = st.sidebar.slider(
    "Redelivery",
    0,
    100,
    20
)

administration = st.sidebar.slider(
    "Administration",
    0,
    50,
    10
)

compensation = st.sidebar.slider(
    "Compensation",
    0,
    100,
    15
)

brand = st.sidebar.slider(
    "Brand Impact",
    0,
    50,
    5
)

# ----------------------------------------------------------
# Dashboard Objects
# ----------------------------------------------------------

dashboard = get_dashboard_summary(df)

kpi = dashboard["kpi"]

route_summary = dashboard["route_summary"]

driver_summary = dashboard["driver_summary"]

root = executive_recommendation(df)

business = build_business_scenarios(
    df,
    optimistic_route=optimistic_route,
    optimistic_target=optimistic_target,
    expected_route=expected_route,
    expected_target=expected_target,
    pessimistic_route=pessimistic_route,
    pessimistic_target=pessimistic_target,
    customer_service=customer_service,
    redelivery=redelivery,
    administration=administration,
    compensation=compensation,
    brand=brand
)

# ==========================================================
# Executive Summary
# ==========================================================

if page == "案例B: TMS運輸監控":

    st.title("案例B: TMS運輸監控")
    st.caption("Data-driven OTD Improvement Strategy")

    st.success(
        """
        **調整 R-03 路線規劃並重新配置 D-07 配送任務，可望於一個月內將整體 OTD 提升至 89%，
        預估每月降低約 NT$34,000 的異常配送成本。**
        """
    )
    st.divider()
    # ==========================================================
    # SCQA
    # ==========================================================

    st.subheader("📌 SCQA Decision Framework")

    scqa_df = pd.DataFrame({

        "Framework":[
            "Situation(共識)",
            "Complication(衝突)",
            "Question(問題)",
            "Answer(建議)"
        ],
        "Summary":[

            "九月整體 OTD 為 82.07%，共有 5,935 筆配送資料，顯示配送績效仍有改善空間。",
            "深入分析發現 R-03 OTD 僅 25.38%，且約 95% 配送異常集中於此路線。",
            "應優先改善司機、路線規劃，還是配送時窗，才能最快提升整體 OTD？",
            "建議優先重整 R-03 路線，同步調整 D-07 配置與教育訓練，可望最快提升整體配送績效。"
        ]
    })

    st.dataframe(
        scqa_df,
        hide_index=True,
        width='stretch'
    )

    st.divider()

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Overall OTD",
            f"{kpi['Overall OTD']} %",
            f"{business.iloc[0]['Target OTD (%)']-kpi['Overall OTD']:.2f}%"
        )

    with col2:

        st.metric(
            "Worst Route",
            dashboard["worst_route"]["路線代碼"],
            f"{90 - dashboard['worst_route']['OTD']:.2f}% to 90%"
        )

    with col3:

        st.metric(
            "Monthly Saving",
            f"NT$ {business.iloc[0]['Monthly Saving']:,.0f}",
            "Optimistic"
        )

    st.divider()

    st.subheader("Driver × Route Analysis")

    pivot = get_driver_route_pivot(df)

    st.plotly_chart(
        plot_driver_route_heatmap(pivot),
        width='stretch'
    )

    st.divider()

    with st.expander("📌 Why should improve R-03 ?"):

        st.markdown("""

### ① Route

- R-03 OTD 僅 **25%**
- 不同司機執行 R-03 時 OTD 都偏低。
- 改善單一路線即可提升整體 OTD。

---

### ② Driver

- D-07 OTD 最低。
- 跨三條路線皆低於平均。
- **R-03** 路線明顯低於其他路線。

---

### ③ Monitoring

- 偵測 249 筆配送異常。
- 約 **95% 配送異常集中於 R-03**

""")

    st.divider()

    st.subheader("風險三情境")

    # fig = plot_business_impact(business)

    # st.plotly_chart(
    #     fig,
    #     width='stretch'
    # )

    st.dataframe(
        business[["Scenario","Strategy", "Current OTD (%)","Target OTD (%)","Monthly Saving"]],
        width='stretch'
    )

# ==========================================================
# OTD Analysis
# ==========================================================

elif page == "🚚 OTD Analysis":

    st.title("🚚 OTD Analysis")

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📈 KPI",
        "🚛 Driver × Route",
        "⚠️ Anomaly",
        "📊 Scenario",
        "📋 Data"
    ])

    # ------------------------------------------------------
    # KPI
    # ------------------------------------------------------

    with tab1:

        st.subheader("Overall KPI")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric(
                "Overall OTD",
                f"{kpi['Overall OTD']}%"
            )

        with col2:
            st.metric(
                "Average Delay",
                f"{kpi['Average Delay']} min"
            )

        with col3:
            st.metric(
                "Damage Rate",
                f"{kpi['Damage Rate']}%"
            )

        with col4:
            st.metric(
                "Failed Orders",
                f"{kpi['Failed Orders']:,}"
            )

        st.divider()

        col1, col2 = st.columns(2)

        with col1:
            st.plotly_chart(
                plot_route_otd(route_summary),
                width='stretch'
            )

        with col2:
            st.plotly_chart(
                plot_driver_otd(driver_summary),
                width='stretch'
            )

        st.divider()

        st.dataframe(
            route_summary,
            width='stretch'
        )

        st.dataframe(
            driver_summary,
            width='stretch'
        )

    # ------------------------------------------------------
    # Driver × Route
    # ------------------------------------------------------

    with tab2:

        st.subheader("Driver × Route Analysis")

        pivot = get_driver_route_pivot(df)

        st.plotly_chart(
            plot_driver_route_heatmap(pivot),
            width='stretch'
        )

        analysis = analyze_worst_driver(df)

        st.info(analysis["Conclusion"])

        st.dataframe(
            analysis["Detail"],
            width='stretch'
        )

    # ------------------------------------------------------
    # Anomaly
    # ------------------------------------------------------

    with tab3:

        st.subheader("IQR Anomaly Detection")

        anomaly_df, anomaly = detect_iqr_anomaly(df)

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric(
                "Anomaly",
                anomaly["Anomaly Count"]
            )

        with col2:
            st.metric(
                "Ratio",
                f"{anomaly['Anomaly Ratio']}%"
            )

        with col3:
            st.metric(
                "Upper Bound",
                anomaly["Upper Bound"]
            )

        st.divider()

        st.plotly_chart(
            plot_delay_distribution(anomaly_df),
            width='stretch'
        )

        col1, col2 = st.columns(2)

        with col1:

            route_anomaly = get_route_anomaly_summary(anomaly_df)

            st.plotly_chart(
                plot_route_anomaly(route_anomaly),
                width='stretch'
            )

        with col2:

            driver_anomaly = get_driver_anomaly_summary(anomaly_df)

            st.plotly_chart(
                plot_driver_anomaly(driver_anomaly),
                width='stretch'
            )

        st.dataframe(
            route_anomaly,
            width='stretch'
        )

        st.dataframe(
            driver_anomaly,
            width='stretch'
        )

    # ------------------------------------------------------
    # Scenario
    # ------------------------------------------------------

    with tab4:

        st.subheader("Scenario Analysis")

        selected_route = st.selectbox(
            "Select Route",
            sorted(df["路線代碼"].unique())
        )

        target = st.slider(
            "Target Route OTD (%)",
            30,
            99,
            90
        )

        scenario = build_route_scenarios(
            df,
            selected_route,
            targets=range(30, 100, 10)
        )

        st.plotly_chart(
            plot_scenario(scenario),
            width='stretch'
        )

        result = simulate_route_improvement(
            df,
            selected_route,
            target
        )

        st.dataframe(
            result,
            width='stretch'
        )

    # ------------------------------------------------------
    # Data
    # ------------------------------------------------------

    with tab5:

        st.subheader("Raw Dataset")

        st.dataframe(
            df,
            width='stretch'
        )

# ==========================================================
# ROI Simulation
# ==========================================================

elif page == "💰 ROI Simulation":

    st.title("💰 Business Impact Simulation")

    # ------------------------------------------------------
    # Live Assumption Card
    # ------------------------------------------------------

    fail_cost = (
        customer_service +
        redelivery +
        administration +
        compensation +
        brand
    )

    st.subheader("⚙ Current Assumption")

    col1, col2 = st.columns([2, 1])

    with col1:

        assumption = pd.DataFrame({

            "Cost Item": [

                "Customer Service",
                "Redelivery",
                "Administration",
                "Compensation",
                "Brand Impact"

            ],

            "NTD / Order": [

                customer_service,
                redelivery,
                administration,
                compensation,
                brand

            ]

        })

        st.dataframe(
            assumption,
            hide_index=True,
            width='stretch'
        )

    with col2:

        st.metric(
            "Fail Cost / Order",
            f"NT$ {fail_cost}"
        )

        st.metric(
            "Monthly Orders",
            f"{kpi['Monthly Orders']:,}"
        )

        st.metric(
            "Current OTD",
            f"{kpi['Overall OTD']:.2f}%"
        )

    st.divider()

    st.caption(
        "Estimate the financial impact of improving OTD under different assumptions."
    )

    st.success(
        f"""
Improving Overall OTD to **89.24%**
could reduce approximately **NT$ {business.iloc[0]['Monthly Saving']:,.0f}**
of abnormal delivery cost per month.
"""
    )

    st.divider()

    

    # ------------------------------------------------------
    # KPI
    # ------------------------------------------------------

    col1, col2, col3 = st.columns(3)

    current_cost = business.iloc[2]["Current Monthly Cost"]
    target_cost = business.iloc[0]["Target Monthly Cost"]
    saving = business.iloc[0]["Monthly Saving"]

    with col1:

        st.metric(

            "Current Monthly Cost",

            f"NT$ {current_cost:,.0f}"

        )

    with col2:

        st.metric(

            "Target Monthly Cost",

            f"NT$ {target_cost:,.0f}"

        )

    with col3:

        st.metric(

            "Monthly Saving",

            f"NT$ {saving:,.0f}"

        )

    st.divider()

    # ------------------------------------------------------
    # Scenario
    # ------------------------------------------------------

    st.subheader("Scenario Comparison")

    st.dataframe(

        business,

        width='stretch'

    )

    st.plotly_chart(

        plot_business_impact(business),

        width='stretch'

    )

    st.divider()

    # ------------------------------------------------------
    # Cost Breakdown
    # ------------------------------------------------------

    st.subheader("Cost Breakdown")

    cost_df = pd.DataFrame({

        "Category":[

            "Customer Service",

            "Redelivery",

            "Administration",

            "Compensation",

            "Brand Impact"

        ],

        "Cost":[

            customer_service,

            redelivery,

            administration,

            compensation,

            brand

        ]

    })

    fig = px.pie(

        cost_df,

        names="Category",

        values="Cost",

        hole=0.45,

        title="Cost per Failed Order"

    )

    fig.update_layout(

        template="plotly_white",

        height=450

    )

    st.plotly_chart(

        fig,

        width='stretch'

    )

    st.divider()

    # ------------------------------------------------------
    # Executive Recommendation
    # ------------------------------------------------------

    st.subheader("Management Recommendation")

    st.info(

        f"""
**Business Insight**

Current abnormal delivery cost is estimated at **NT$ {current_cost:,.0f} per month**.

If Overall OTD can be improved to **89.24%**, monthly abnormal cost may decrease to
**NT$ {target_cost:,.0f}**, resulting in an estimated saving of

### **NT$ {saving:,.0f} / month**

Priority actions:

① Improve R-03 route design

② Reassign D-07 delivery tasks

③ Monitor OTD weekly using dashboard KPI

"""
    )

# ==========================================================
# Interactive Delivery Map
# ==========================================================

elif page == "📍 Interactive Delivery Map":

    import streamlit.components.v1 as components
    from pathlib import Path

    st.title("📍 Interactive Delivery Map")

    st.caption(
        "Interactive Folium map generated from September delivery records."
    )

    st.info(
        """
This map was pre-generated using Folium.

The dashboard only loads the HTML file to improve loading speed
and provide a smoother interactive experience.
"""
    )

    st.divider()

    map_path = Path("../dashboard/OTD_Map.html")

    if map_path.exists():

        with open(map_path, "r", encoding="utf-8") as f:
            html = f.read()

        components.html(
            html,
            height=700,
            scrolling=True
        )

    else:

        st.error("❌ output/OTD_Map.html not found.")

# ==========================================================
# About
# ==========================================================

elif page == "ℹ️ About":

    st.title("ℹ️ About")

    st.caption("Smart Logistics AI Dashboard")

    st.markdown("""
This dashboard demonstrates an end-to-end logistics analytics workflow,
covering warehouse operations, transportation performance,
supplier evaluation and executive decision support.

The project was developed as a portfolio to showcase how
Python, Business Intelligence and Data Analytics can support
real-world logistics management.
""")

    st.divider()

    st.subheader("📦 Project Modules")

    module_df = pd.DataFrame({
        "Module":[
            "M1",
            "M2",
            "M3",
            "M4",
            "M5"
        ],
        "Topic":[
            "KPI Dashboard",
            "Warehouse ABC Analysis",
            "OTD & Transportation Analysis",
            "Supplier Performance Evaluation",
            "Executive Decision Support"
        ],
        "Status":[
            "✅",
            "✅",
            "✅",
            "✅",
            "✅"
        ]
    })

    st.dataframe(
        module_df,
        hide_index=True,
        width='stretch'
    )

    st.divider()

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("🛠 Technology Stack")

        st.markdown("""
- Python
- Pandas
- NumPy
- Plotly
- Folium
- Streamlit
- Jupyter Notebook
- VS Code
""")

    with col2:

        st.subheader("📂 Project Structure")

        st.code(
"""project/
│
├── data/
├── images/
├── output/
├── src/
│   ├── otd.py
│   ├── warehouse.py
│   ├── supplier.py
│
├── streamlit_app.py
└── README.md"""
        )

    st.divider()

    st.subheader("📈 Analytics Workflow")

    st.markdown("""
```
Raw Data
↓
Data Cleaning
↓
Feature Engineering
↓
Business KPI
↓
Root Cause Analysis
↓
Scenario Analysis
↓
Business Impact
↓
Executive Dashboard
```
    """)

    st.divider()

#     st.subheader("👤 Author")

#     st.markdown("""
# **Yi-Hsuan Chen**

# Master of Civil Engineering (Transportation)

# National Taiwan University

# Focus Areas

# - Logistics Analytics
# - Business Intelligence
# - Supply Chain Analytics
# - Python Data Analysis
# """)

#     st.divider()

    st.info(
"""
Smart Logistics AI Dashboard

Version 2.0

© 2026 Yi-Hsuan Chen
"""
    )

# ==========================================================
# Warehouse Analysis
# ==========================================================

elif page == "📦 Warehouse":

    st.title("📦 Warehouse Analysis")

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "Overview",
        "ABC Analysis",
        "Layout",
        "Scenario",
        "Raw Data"
    ])

    # ------------------------------------------------------
    # Overview
    # ------------------------------------------------------

    with tab1:

        st.subheader("Warehouse KPI")

        kpi = warehouse_kpi(warehouse)

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Total SKU",
            kpi["Total SKU"]
        )

        c2.metric(
            "Shipment",
            f"{kpi['Total Shipment']:,}"
        )

        c3.metric(
            "Avg Distance",
            f"{kpi['Average Distance (m)']:.2f} m"
        )

        c4.metric(
            "Picking Time",
            f"{kpi['Picking Time (hr/day)']:.2f} hr"
        )

        st.divider()

        col1, col2 = st.columns(2)

        with col1:

            st.plotly_chart(
                plot_abc_summary(abc_summary),
                width='stretch'
            )

        with col2:

            st.plotly_chart(
                plot_pareto(abc),
                width='stretch',
                key="warehouse_overview_pareto"
            )
    
    # ------------------------------------------------------
    # ABC
    # ------------------------------------------------------

    with tab2:

        st.subheader("ABC Classification")

        st.plotly_chart(
            plot_pareto(abc),
            width='stretch',
            key="warehouse_abc_pareto"
        )

        st.dataframe(
            abc_summary,
            width='stretch'
        )

        st.dataframe(
            abc,
            width='stretch'
        )

    # ------------------------------------------------------
    # Layout
    # ------------------------------------------------------

    with tab3:

        st.subheader("Warehouse Layout")

        # st.plotly_chart(
        #     plot_warehouse_layout(layout_grid),
        #     width='stretch',
        #     key="warehouse_layout"
        # )

        col1, col2 = st.columns([5,1])

        with col1:

            st.plotly_chart(
                plot_warehouse_layout(layout_grid),
                width='stretch',
                key="warehouse_layout"
            )

        with col2:

            st.markdown("### 📖 Legend")

            st.markdown("🟥 **A Class**")
            st.caption("Top 80% Shipment")

            st.markdown("🟧 **B Class**")
            st.caption("Next 15% Shipment")

            st.markdown("🟨 **C Class**")
            st.caption("Remaining 5% Shipment")

            st.divider()

            st.markdown("🚚 **Dock**")
            st.caption("Shipping / Receiving")

            st.markdown("🔷 **Golden Zone**")
            st.caption("Closest Picking Area")

        st.plotly_chart(
            plot_walking_cost(warehouse),
            width='stretch'
        )

        st.dataframe(
            warehouse,
            width='stretch'
        )

    # ------------------------------------------------------
    # Scenario
    # ------------------------------------------------------

    with tab4:

        st.subheader("Scenario Analysis")

        col1,col2 = st.columns(2)

        with col1:

            st.plotly_chart(
                plot_warehouse_layout(layout_before),
                key="before"
            )

        with col2:

            st.plotly_chart(
                plot_warehouse_layout(layout_after),
                key="after"
            )

        st.subheader("📋 Warehouse Assumptions")

        assumption = pd.DataFrame({

            "Item":[
                "Warehouse Size",
                "Storage Capacity",
                "Total SKU",
                "Distance Metric",
                "Grid Length",
                "Walking Speed",
                "Dock Location",
                "ABC Classification"
            ],

            "Assumption":[
                "5 × 10 Locations",
                "2 SKU / Location",
                "100 SKU",
                "Manhattan Distance",
                "2 m / Grid",
                "60 m / min",
                "Bottom Center",
                "80% / 15% / 5%"
            ]

        })

        st.dataframe(
            assumption,
            hide_index=True,
            width='stretch'
        )

        st.dataframe(improvement)

        st.info(
            """
Scenario Analysis compares the warehouse layout
before and after ABC optimization.

(Coming Soon)
"""
        )

    # ------------------------------------------------------
    # Raw Data
    # ------------------------------------------------------

    with tab5:

        st.dataframe(
            warehouse_df,
            width='stretch'
        )

# ==========================================================
# Case A : Warehouse Management System
# ==========================================================

elif page == "案例A: WMS倉儲管理":

    st.title("案例A: WMS倉儲管理")

    # ==========================
    # Executive Summary
    # ==========================

    st.success("""
### Executive Recommendation

重新配置 ABC 儲位後，可將熱門 SKU 集中於 Golden Zone，
平均揀貨距離下降 **58.5%**，
每日揀貨工時同步下降 **58.5%**，
在 **不增加任何倉儲空間** 的前提下提升整體揀貨效率。
""")

    st.divider()

    # ==========================
    # SCQA
    # ==========================

    st.subheader("📖 SCQA")

    scqa = pd.DataFrame({

        "Section":[
            "Situation",
            "Complication",
            "Question",
            "Answer"
        ],

        "Description":[
            "目前倉庫共有 100 SKU、50 個儲位，每個儲位可存放 2 個 SKU。",
            "原始儲位依商品順序配置，熱門 SKU 分散於各區，增加揀貨距離。",
            "如何在不增加倉儲空間下提升揀貨效率？",
            "利用 ABC Analysis 將 A 類商品集中配置於靠近出入口的位置，重新規劃儲位。"
        ]

    })

    st.dataframe(
        scqa,
        hide_index=True,
        width='stretch'
    )

    st.divider()

    # ==========================
    # KPI
    # ==========================

    st.subheader("📈 KPI Summary")

    improvement = warehouse_improvement(
        warehouse_before,
        warehouse_after
    )

    before_distance = improvement.iloc[0]["Before"]
    after_distance = improvement.iloc[0]["After"]

    improve = improvement.iloc[0]["Improvement (%)"]

    before_time = improvement.iloc[1]["Before"]
    after_time = improvement.iloc[1]["After"]

    c1,c2,c3,c4 = st.columns(4)

    c1.metric(
        "Average Distance",
        f"{after_distance:.2f} m",
        f"-{improve:.1f}%"
    )

    c2.metric(
        "Picking Time",
        f"{after_time:.2f} hr/day",
        f"-{improve:.1f}%"
    )

    c3.metric(
        "Total SKU",
        100
    )

    c4.metric(
        "Warehouse",
        "5 × 10"
    )

    st.divider()

    # ==========================
    # Layout
    # ==========================

    st.subheader("📦 Optimized Warehouse Layout")

    col1, col2 = st.columns([5,1])

    with col1:

        st.plotly_chart(
            plot_warehouse_layout(layout_grid),
            width='stretch',
            key="warehouse_layout"
        )

    with col2:

        st.markdown("### 📖 Legend")

        st.markdown("🟥 **A Class**")
        st.caption("Top 80% Shipment")

        st.markdown("🟧 **B Class**")
        st.caption("Next 15% Shipment")

        st.markdown("🟨 **C Class**")
        st.caption("Remaining 5% Shipment")

        st.divider()

        st.markdown("🚚 **Dock**")
        st.caption("Shipping / Receiving")

        st.markdown("🔷 **Golden Zone**")
        st.caption("Closest Picking Area")

    st.divider()

    # ==========================
    # MECE
    # ==========================

    st.subheader("📌 Three MECE Supports")

    with st.expander("① ABC Storage Strategy", expanded=True):

        st.markdown("""
**Recommendation**

將 A 類商品集中於 Golden Zone，
降低熱門商品平均移動距離。

**Evidence**

- A Class 約占總出貨量 80%
- 優先配置於 Dock 附近
""")

    with st.expander("② Warehouse Capacity Optimization"):

        st.markdown("""
**Recommendation**

每個儲位可放置 2 個 SKU，
充分利用 50 個儲位。

**Evidence**

- 100 SKU
- 50 Storage Locations
- Capacity = 2 SKU / Location
""")

    with st.expander("③ Picking Efficiency Improvement"):

        st.markdown(f"""
**Recommendation**

重新配置後：

- 平均揀貨距離下降 **{improve:.1f}%**
- 每日揀貨工時同步下降 **{improve:.1f}%**

可有效提升揀貨效率。
""")

    st.divider()

    # ==========================
    # Risk Scenario
    # ==========================

    st.subheader("⚠️ Three Scenarios")

    scenario = pd.DataFrame({

        "Scenario":[
            "🟢 Optimistic",
            "🟡 Expected",
            "🔴 Do Nothing"
        ],

        "Description":[
            "熱門 SKU 維持穩定，可持續降低揀貨距離。",
            "ABC 每月重新分類，可維持改善效果。",
            "維持原配置，揀貨距離與工時持續增加。"
        ],

        "Expected Benefit":[
            f"{improve:.1f}% Distance Reduction",
            "30~40% Distance Reduction",
            "0%"
        ],

        "Action":[
            "持續優化 Golden Zone",
            "每月更新 ABC",
            "維持現況"
        ]

    })

    st.dataframe(
        scenario,
        hide_index=True,
        width='stretch'
    )

    st.divider()

    st.info("""
### 💡 Final Recommendation

利用 ABC Analysis 重新規劃儲位，在 **不增加任何倉儲面積** 的前提下，
即可有效降低揀貨距離與揀貨工時，是低成本、高效益的倉儲改善方案。
""")
    
# ==========================================================
# Case C : Supplier Evaluation
# ==========================================================

elif page == "案例C: 供應商評估":

    st.title("案例C: 供應商評估")

    executive = executive_supplier_summary(supplier_summary)
    scenario = supplier_scenario(supplier_summary)

    # ======================================================
    # Executive Recommendation
    # ======================================================

    st.success(
    f"""
### Executive Recommendation

建議建立 **Supplier Scorecard** 作為採購決策標準，
優先改善 **交期變異** 與 **品質異常** 供應商，
並建立第二供應來源，以提升供應鏈韌性。

**目前平均供應商評分：{executive["KPI"]["Average Score"]:.2f} 分**
"""
    )

    st.divider()

    # ======================================================
    # SCQA
    # ======================================================

    st.subheader("📖 SCQA")

    scqa = pd.DataFrame({

        "Section":[
            "Situation",
            "Complication",
            "Question",
            "Answer"
        ],

        "Description":[
            "目前供應商提供不同 SKU，交期、品質及成本表現皆有差異。",
            "缺乏一致評估標準，採購決策容易依賴經驗。",
            "哪些供應商應維持合作？哪些需要改善或建立備援？",
            "建立 Delivery × Quality × Cost 三維評分制度，作為供應商管理依據。"
        ]

    })

    st.dataframe(
        scqa,
        hide_index=True,
        width='stretch'
    )

    st.divider()

    # ======================================================
    # KPI
    # ======================================================

    st.subheader("📈 KPI Summary")

    c1,c2,c3,c4 = st.columns(4)

    c1.metric(
        "Supplier",
        executive["KPI"]["Supplier"]
    )

    c2.metric(
        "Average Score",
        executive["KPI"]["Average Score"]
    )

    c3.metric(
        "Average LT",
        f'{executive["KPI"]["Average LT"]} days'
    )

    c4.metric(
        "Quality Rate",
        f'{executive["KPI"]["Quality Rate"]:.2f}%'
    )

    st.divider()

    # ======================================================
    # Key Figure
    # ======================================================

    st.subheader("📊 Supplier Performance Matrix")

    st.plotly_chart(
        plot_supplier_matrix(supplier_summary),
        width='stretch',
        key="caseC_matrix"
    )

    st.divider()

    # ======================================================
    # MECE
    # ======================================================

    st.subheader("📌 Three MECE Supports")

    with st.expander("① Delivery Performance", expanded=True):

        st.markdown("""
**Recommendation**

建立 Lead Time 與交期變異監控機制，降低供應延遲風險。

**Evidence**

- Delivery Score
- Average Lead Time
- LT Variance
""")

    with st.expander("② Quality Performance"):

        st.markdown("""
**Recommendation**

持續追蹤品質異常率，要求高風險供應商提出改善計畫。

**Evidence**

- Quality Score
- 品質不良率
""")

    with st.expander("③ Cost Competitiveness"):

        st.markdown("""
**Recommendation**

定期比較採購價格，兼顧成本與供應穩定。

**Evidence**

- Average Unit Cost
- Cost Score
""")

    st.divider()

    # ======================================================
    # Risk Scenario
    # ======================================================

    st.subheader("⚠️ 風險三情境")

    st.dataframe(
        scenario,
        hide_index=True,
        width='stretch'
    )

    st.divider()

    st.info(
"""
### 💡 Final Recommendation

建議建立 **Supplier Scorecard** 作為標準採購流程，
每季更新 Delivery、Quality 與 Cost 評分，
針對 C、D 級供應商建立第二供應來源，
降低供應鏈中斷風險並提升採購決策品質。
"""
)


elif page == "🏭 Supplier":

    st.title("🏭 Supplier")

    tab1, tab2, tab3 = st.tabs([
        "📊 Supplier Scorecard",
        "📈 Performance Analysis",
        "📋 Detail Table"
    ])

    with tab1:

        st.subheader("📊 Supplier Scorecard")

        col1, col2 = st.columns([2,1])

        with col1:
            st.plotly_chart(
                plot_supplier_matrix(supplier_summary),
                width='stretch',
                key="supplier_matrix"
            )

        with col2:
            st.plotly_chart(
                plot_supplier_grade(supplier_summary),
                width='stretch',
                key="supplier_grade"
            )

    with tab2:

        st.subheader("📈 Performance Analysis")
        col1, col2 = st.columns(2)

        with col1:
            st.plotly_chart(
                plot_supplier_bar(supplier_summary),
                width='stretch',
                key="supplier_bar"
            )

        with col2:

            supplier_name = st.selectbox(
                "Supplier",
                supplier_summary["供應商"]
            )

            st.plotly_chart(
                plot_supplier_radar(
                    supplier_summary,
                    supplier_name
                ),
                width='stretch',
                key="supplier_radar"
            )

        st.plotly_chart(
            plot_lt_box(supplier_full),
            width='stretch',
            key="supplier_lt"
        )

        st.plotly_chart(
            plot_supplier_heatmap(supplier_summary),
            width='stretch',
            key="supplier_heatmap"
        )

    with tab3:

        st.subheader("📋 Detail Table")
        st.dataframe(
            supplier_summary,
            width='stretch',
            hide_index=True
        )