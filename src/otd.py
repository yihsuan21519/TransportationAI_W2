"""
==========================================================
OTD Analysis Module
Smart Logistics AI Project

Author : Yi-Hsuan Chen
==========================================================
"""

# ==========================================================
# Import
# ==========================================================

import pandas as pd
import numpy as np

import plotly.express as px
import plotly.graph_objects as go


# ==========================================================
# Load Data
# ==========================================================

def load_otd_data(csv_path):
    """
    Read delivery csv.

    Parameters
    ----------
    csv_path : str

    Returns
    -------
    DataFrame
    """

    df = pd.read_csv(csv_path)

    datetime_cols = [
        "預計到達",
        "實際到達",
        "客戶時窗起",
        "客戶時窗迄"
    ]

    for col in datetime_cols:
        df[col] = pd.to_datetime(df[col])

    return df


# ==========================================================
# Calculate Delay
# ==========================================================

def calculate_delay(df):

    df = df.copy()
    df["偏移分鐘"] = (
        df["實際到達"]
        -
        df["預計到達"]
    ).dt.total_seconds() / 60

    return df


# ==========================================================
# Calculate OTD
# ==========================================================

def calculate_otd(df):
    df = df.copy()
    df["OTD"] = (
        (df["實際到達"] >= df["客戶時窗起"])
        &
        (df["實際到達"] <= df["客戶時窗迄"])
    )

    return df


# ==========================================================
# Time Period
# ==========================================================

def add_time_period(df):

    df = df.copy()
    hour = df["預計到達"].dt.hour

    df["到達時段"] = np.select(
        [
            hour < 12,
            hour < 18
        ],
        [
            "Morning",
            "Afternoon"
        ],
        default="Evening"
    )

    return df


# ==========================================================
# Preprocess
# ==========================================================

def preprocess_otd(df):
    df = calculate_delay(df)
    df = calculate_otd(df)
    df = add_time_period(df)

    return df

# ==========================================================
# Overall KPI
# ==========================================================

def get_overall_kpi(df):
    total_orders = len(df)
    failed_orders = (~df["OTD"]).sum()
    overall_otd = df["OTD"].mean() * 100
    average_delay = df["偏移分鐘"].mean()
    median_delay = df["偏移分鐘"].median()
    damage_rate = df["貨損旗標"].mean() * 100

    return {
        "Monthly Orders": total_orders,
        "Failed Orders": failed_orders,
        "Overall OTD": round(overall_otd, 2),
        "Average Delay": round(average_delay, 2),
        "Median Delay": round(median_delay, 2),
        "Damage Rate": round(damage_rate, 2)
    }


# ==========================================================
# Route Summary
# ==========================================================

def get_route_summary(df):
    route_summary = (
        df.groupby("路線代碼")
        .agg(
            OTD=("OTD", lambda x: x.mean() * 100),
            訂單數=("訂單編號", "count"),
            平均延遲=("偏移分鐘", "mean"),
            貨損率=("貨損旗標", lambda x: x.mean() * 100)
        )
        .round(2)
        .reset_index()
        .sort_values("OTD")
    )
    return route_summary


# ==========================================================
# Driver Summary
# ==========================================================

def get_driver_summary(df):
    driver_summary = (
        df.groupby("司機代碼")
        .agg(
            OTD=("OTD", lambda x: x.mean() * 100),
            訂單數=("訂單編號", "count"),
            平均延遲=("偏移分鐘", "mean"),
            貨損率=("貨損旗標", lambda x: x.mean() * 100)
        )
        .round(2)
        .reset_index()
        .sort_values("OTD")
    )
    return driver_summary


# ==========================================================
# Worst Route / Driver
# ==========================================================

def get_worst_route(route_summary):
    return route_summary.iloc[0]


def get_worst_driver(driver_summary):
    return driver_summary.iloc[0]


# ==========================================================
# Dashboard Summary
# ==========================================================

def get_dashboard_summary(df):
    kpi = get_overall_kpi(df)
    route = get_route_summary(df)
    driver = get_driver_summary(df)

    return {
        "kpi": kpi,
        "route_summary": route,
        "driver_summary": driver,
        "worst_route": route.iloc[0],
        "worst_driver": driver.iloc[0]
    }

# ==========================================================
# Driver × Route Analysis
# ==========================================================

def get_driver_route_summary(df):
    summary = (
        df.groupby(["司機代碼", "路線代碼"])
        .agg(
            OTD=("OTD", lambda x: x.mean() * 100),
            訂單數=("訂單編號", "count"),
            平均延遲=("偏移分鐘", "mean")
        )
        .round(2)
        .reset_index()
        .sort_values(["司機代碼", "OTD"])
    )
    return summary


# ==========================================================
# Driver × Route Pivot
# ==========================================================

def get_driver_route_pivot(df):
    pivot = (
        df.pivot_table(
            index="司機代碼",
            columns="路線代碼",
            values="OTD",
            aggfunc=lambda x: x.mean() * 100
        )
        .round(2)
    )
    return pivot


# ==========================================================
# Worst Driver Detail
# ==========================================================

def get_worst_driver_detail(df):
    driver_summary = get_driver_summary(df)
    worst_driver = driver_summary.iloc[0]["司機代碼"]

    detail = (
        df[df["司機代碼"] == worst_driver]
        .groupby("路線代碼")
        .agg(
            OTD=("OTD", lambda x: x.mean() * 100),
            訂單數=("訂單編號", "count"),
            平均延遲=("偏移分鐘", "mean")
        )
        .round(2)
        .reset_index()
        .sort_values("OTD")
    )

    return worst_driver, detail


# ==========================================================
# Route Diagnosis
# ==========================================================

def analyze_worst_driver(df):

    worst_driver, detail = get_worst_driver_detail(df)

    avg_otd = detail["OTD"].mean()
    std_otd = detail["OTD"].std()

    if std_otd > 20:
        issue = "Route Issue"
        conclusion = "此司機僅部分路線績效偏低，主因較可能來自路線規劃。"

    elif avg_otd < 80:
        issue = "Driver Issue"
        conclusion = "此司機於所有路線皆偏低，主因較可能來自司機表現。"

    else:
        issue = "Mixed Issue"
        conclusion = "司機與路線皆可能影響 OTD，建議同步改善。"

    return {
        "Worst Driver": worst_driver,
        "Average OTD": round(avg_otd, 2),
        "Std OTD": round(std_otd, 2),
        "Issue": issue,
        "Conclusion": conclusion,
        "Detail": detail
    }


# ==========================================================
# Executive Summary
# ==========================================================

def get_control_variable_summary(df):

    analysis = analyze_worst_driver(df)

    return {
        "Worst Driver": analysis["Worst Driver"],
        "Issue": analysis["Issue"],
        "Conclusion": analysis["Conclusion"]
    }

# ==========================================================
# Root Cause Analysis
# ==========================================================

def root_cause_analysis(df):

    route_summary = get_route_summary(df)
    driver_summary = get_driver_summary(df)

    worst_route = route_summary.iloc[0]
    worst_driver = driver_summary.iloc[0]

    # Driver × Route
    _, driver_detail = get_worst_driver_detail(df)

    # Worst Route 的所有司機
    route_detail = (
        df[df["路線代碼"] == worst_route["路線代碼"]]
        .groupby("司機代碼")
        .agg(
            OTD=("OTD", lambda x: x.mean() * 100),
            訂單數=("訂單編號", "count"),
            平均延遲=("偏移分鐘", "mean")
        )
        .round(2)
        .reset_index()
        .sort_values("OTD")
    )

    # Route 是否普遍偏低
    poor_route = (route_detail["OTD"] < 80).sum()

    # Driver 是否跨路線皆偏低
    poor_driver = (driver_detail["OTD"] < 80).sum()

    if poor_route >= 2 and poor_driver >= 2:

        issue = "Mixed Issue"

        summary = (
            f"{worst_route['路線代碼']} 為主要瓶頸，"
            f"{worst_driver['司機代碼']} 亦存在跨路線績效偏低，"
            "建議優先改善路線，同步安排司機教育訓練。"
        )

    elif poor_route >= 2:

        issue = "Route Issue"

        summary = (
            f"{worst_route['路線代碼']} 為主要病灶，"
            "不同司機皆出現偏低 OTD，"
            "建議優先重新規劃路線。"
        )

    elif poor_driver >= 2:

        issue = "Driver Issue"

        summary = (
            f"{worst_driver['司機代碼']} 於多條路線皆表現偏低，"
            "建議重新配置配送任務並安排教育訓練。"
        )

    else:

        issue = "No Significant Issue"

        summary = (
            "未觀察到明顯集中問題，建議持續監控。"
        )

    return {

        "Issue": issue,

        "Summary": summary,

        "Worst Route": worst_route,

        "Worst Driver": worst_driver,

        "Route Detail": route_detail,

        "Driver Detail": driver_detail

    }


# ==========================================================
# Executive Recommendation
# ==========================================================

def executive_recommendation(df):

    result = root_cause_analysis(df)

    recommendation = {

        "Main Issue": result["Issue"],

        "Summary": result["Summary"],

        "Action 1": "優先改善 R-03 路線規劃",

        "Action 2": "重新配置 D-07 配送任務",

        "Action 3": "建立 Dashboard 持續監控"

    }

    return recommendation

# ==========================================================
# IQR Anomaly Detection
# ==========================================================

def detect_iqr_anomaly(df):

    df = df.copy()

    q1 = df["偏移分鐘"].quantile(0.25)
    q3 = df["偏移分鐘"].quantile(0.75)

    iqr = q3 - q1

    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr

    df["異常旗標"] = (
        (df["偏移分鐘"] < lower) |
        (df["偏移分鐘"] > upper)
    )

    summary = {
        "Q1": round(q1, 2),
        "Q3": round(q3, 2),
        "IQR": round(iqr, 2),
        "Lower Bound": round(lower, 2),
        "Upper Bound": round(upper, 2),
        "Anomaly Count": int(df["異常旗標"].sum()),
        "Anomaly Ratio": round(df["異常旗標"].mean() * 100, 2)
    }

    return df, summary


# ==========================================================
# Route Anomaly Summary
# ==========================================================

def get_route_anomaly_summary(df):

    summary = (
        df.groupby("路線代碼")
        .agg(
            異常數=("異常旗標", "sum"),
            訂單數=("訂單編號", "count")
        )
        .reset_index()
    )

    summary["異常率"] = (
        summary["異常數"] /
        summary["訂單數"] * 100
    ).round(2)

    return summary.sort_values(
        "異常率",
        ascending=False
    )


# ==========================================================
# Driver Anomaly Summary
# ==========================================================

def get_driver_anomaly_summary(df):

    summary = (
        df.groupby("司機代碼")
        .agg(
            異常數=("異常旗標", "sum"),
            訂單數=("訂單編號", "count")
        )
        .reset_index()
    )

    summary["異常率"] = (
        summary["異常數"] /
        summary["訂單數"] * 100
    ).round(2)

    return summary.sort_values(
        "異常率",
        ascending=False
    )


# ==========================================================
# Time Anomaly Summary
# ==========================================================

def get_time_anomaly_summary(df):

    summary = (
        df.groupby("到達時段")
        .agg(
            異常數=("異常旗標", "sum"),
            訂單數=("訂單編號", "count")
        )
        .reset_index()
    )

    summary["異常率"] = (
        summary["異常數"] /
        summary["訂單數"] * 100
    ).round(2)

    return summary.sort_values(
        "異常率",
        ascending=False
    )

# ==========================================================
# Route Scenario Analysis
# ==========================================================

def simulate_route_improvement(df, route_code, target_otd):

    df = df.copy()

    current = get_route_summary(df)

    if route_code not in current["路線代碼"].values:
        raise ValueError(f"{route_code} not found.")

    current_route_otd = current.loc[
        current["路線代碼"] == route_code,
        "OTD"
    ].iloc[0]

    total_orders = len(df)
    route_orders = (df["路線代碼"] == route_code).sum()

    overall_current = df["OTD"].mean() * 100

    improvement = (
        target_otd - current_route_otd
    ) / 100

    overall_new = overall_current + (
        improvement * route_orders / total_orders * 100
    )

    result = pd.DataFrame({

        "Route":[route_code],

        "Current Route OTD":[round(current_route_otd,2)],

        "Target Route OTD":[round(target_otd,2)],

        "Current Overall OTD":[round(overall_current,2)],

        "Estimated Overall OTD":[round(overall_new,2)],

        "Improvement":[round(overall_new-overall_current,2)]

    })

    return result


# ==========================================================
# Multi Scenario
# ==========================================================

def build_route_scenarios(

    df,

    route_code,

    targets=(30,40,50,60,70,80,90,95)

):

    scenarios=[]

    for target in targets:

        scenarios.append(

            simulate_route_improvement(

                df,

                route_code,

                target

            )

        )

    return pd.concat(

        scenarios,

        ignore_index=True

    )


# ==========================================================
# Best Scenario
# ==========================================================

def get_best_route_scenario(df, route_code):

    scenario = build_route_scenarios(df, route_code)

    return scenario.sort_values(

        "Estimated Overall OTD",

        ascending=False

    ).iloc[0]


# ==========================================================
# Executive Scenario Summary
# ==========================================================

def executive_scenario(df):

    worst_route = get_route_summary(df).iloc[0]["路線代碼"]

    best = get_best_route_scenario(df, worst_route)

    summary = (

        f"若將 {worst_route} "

        f"由 {best['Current Route OTD']:.1f}% "

        f"提升至 {best['Target Route OTD']:.1f}% ，"

        f"整體 OTD 可由 "

        f"{best['Current Overall OTD']:.2f}% "

        f"提升至 "

        f"{best['Estimated Overall OTD']:.2f}% "

        f"(+{best['Improvement']:.2f}%)"

    )

    return {

        "Scenario":best,

        "Summary":summary

    }

# ==========================================================
# Business Impact Simulation
# ==========================================================

def simulate_business_impact(
    df,
    target_otd,
    customer_service=30,
    redelivery=20,
    administration=10,
    compensation=15,
    brand=5
):

    total_orders = len(df)
    current_otd = df["OTD"].mean() * 100

    fail_cost = (
        customer_service +
        redelivery +
        administration +
        compensation +
        brand
    )

    current_fail = total_orders * (1 - current_otd / 100)
    target_fail = total_orders * (1 - target_otd / 100)

    current_cost = current_fail * fail_cost
    target_cost = target_fail * fail_cost

    saving = max(0, round(current_cost - target_cost))

    result = pd.DataFrame({
        "Current OTD (%)":[round(current_otd,2)],
        "Target OTD (%)":[round(target_otd,2)],
        "Monthly Orders":[total_orders],
        "Current Failed Orders":[round(current_fail)],
        "Target Failed Orders":[round(target_fail)],
        "Cost per Failed Order":[fail_cost],
        "Current Monthly Cost":[round(current_cost)],
        "Target Monthly Cost":[round(target_cost)],
        "Monthly Saving":[round(saving)]
    })

    return result


# ==========================================================
# Three Scenario Simulation
# ==========================================================

# ==========================================================
# Business Scenario Builder
# ==========================================================

def build_business_scenarios(
    df,
    optimistic_route="R-03",
    optimistic_target=90,
    expected_route="R-03",
    expected_target=80,
    pessimistic_route="R-03",
    pessimistic_target=60,
    customer_service=30,
    redelivery=20,
    administration=10,
    compensation=15,
    brand=5
):

    scenarios = []

    settings = [
        ("Optimistic", optimistic_route, optimistic_target),
        ("Expected", expected_route, expected_target),
        ("Pessimistic", pessimistic_route, pessimistic_target)
    ]

    for name, route, target in settings:

        # Route Scenario
        route_result = simulate_route_improvement(
            df,
            route,
            target
        )

        overall_otd = route_result.iloc[0]["Estimated Overall OTD"]

        # Business Impact
        business = simulate_business_impact(
            df,
            overall_otd,
            customer_service=customer_service,
            redelivery=redelivery,
            administration=administration,
            compensation=compensation,
            brand=brand
        )

        business.insert(
            0,
            "Scenario",
            name
        )

        business.insert(
            1,
            "Strategy",
            f"{route} → {target}%"
        )

        business.insert(
            2,
            "Improvement Route",
            route
        )

        business.insert(
            3,
            "Route Target OTD (%)",
            target
        )

        scenarios.append(business)

    # ----------------------------
    # Do Nothing
    # ----------------------------

    current_otd = df["OTD"].mean() * 100

    current = simulate_business_impact(
        df,
        current_otd,
        customer_service=customer_service,
        redelivery=redelivery,
        administration=administration,
        compensation=compensation,
        brand=brand
    )

    current["Monthly Saving"] = 0

    current.insert(0, "Scenario", "Do Nothing")
    current.insert(1, "Strategy", "No Action")
    current.insert(2, "Improvement Route", "-")
    current.insert(3, "Route Target OTD (%)", "-")

    scenarios.append(current)

    return pd.concat(
        scenarios,
        ignore_index=True
    )

# ==========================================================
# Executive Business Summary
# ==========================================================

def executive_business_summary(df, **scenario_kwargs):

    scenario = build_business_scenarios(df, **scenario_kwargs)

    best = scenario.iloc[0]

    summary = (
        f"若採用 {best['Strategy']}，"
        f"整體 OTD 可提升至 {best['Target OTD (%)']:.2f}% ，"
        f"每月約可降低 NT$ {best['Monthly Saving']:,.0f} 的異常配送成本。"
    )

    return {
        "Scenario": scenario,
        "Summary": summary
    }

# ==========================================================
# Route OTD
# ==========================================================

def plot_route_otd(route_summary):

    fig = px.bar(
        route_summary.sort_values("OTD"),
        x="路線代碼",
        y="OTD",
        color="OTD",
        text="OTD",
        title="Route OTD Comparison",
        color_continuous_scale="RdYlGn"
    )

    fig.update_traces(
        texttemplate="%{text:.1f}%",
        textposition="outside"
    )

    fig.update_layout(
        template="plotly_white",
        coloraxis_showscale=False,
        xaxis_title="Route",
        yaxis_title="OTD (%)",
        height=450
    )

    return fig


# ==========================================================
# Driver OTD
# ==========================================================

def plot_driver_otd(driver_summary):

    fig = px.bar(
        driver_summary.sort_values("OTD"),
        x="司機代碼",
        y="OTD",
        color="OTD",
        text="OTD",
        title="Driver OTD Comparison",
        color_continuous_scale="RdYlGn"
    )

    fig.update_traces(
        texttemplate="%{text:.1f}%",
        textposition="outside"
    )

    fig.update_layout(
        template="plotly_white",
        coloraxis_showscale=False,
        xaxis_title="Driver",
        yaxis_title="OTD (%)",
        height=450
    )

    return fig


# ==========================================================
# Driver × Route Heatmap
# ==========================================================

def plot_driver_route_heatmap(pivot):

    fig = px.imshow(
        pivot,
        aspect="auto",
        color_continuous_scale="RdYlGn",
        text_auto=".1f",
        title="Driver × Route OTD Heatmap"
    )

    fig.update_layout(
        template="plotly_white",
        height=500,
        coloraxis_colorbar_title="OTD (%)"
    )

    return fig


# ==========================================================
# Delay Distribution
# ==========================================================

def plot_delay_distribution(df):

    fig = px.histogram(
        df,
        x="偏移分鐘",
        nbins=40,
        title="Delay Distribution"
    )

    fig.add_vline(
        x=df["偏移分鐘"].median(),
        line_dash="dash",
        annotation_text="Median"
    )

    fig.update_layout(
        template="plotly_white",
        xaxis_title="Delay (min)",
        yaxis_title="Orders",
        height=450
    )

    return fig


# ==========================================================
# Route Anomaly
# ==========================================================

def plot_route_anomaly(route_anomaly):

    fig = px.bar(
        route_anomaly,
        x="路線代碼",
        y="異常率",
        color="異常率",
        text="異常率",
        title="Route Anomaly Rate",
        color_continuous_scale="Reds"
    )

    fig.update_traces(
        texttemplate="%{text:.2f}%",
        textposition="outside"
    )

    fig.update_layout(
        template="plotly_white",
        coloraxis_showscale=False,
        height=450
    )

    return fig


# ==========================================================
# Driver Anomaly
# ==========================================================

def plot_driver_anomaly(driver_anomaly):

    fig = px.bar(
        driver_anomaly,
        x="司機代碼",
        y="異常率",
        color="異常率",
        text="異常率",
        title="Driver Anomaly Rate",
        color_continuous_scale="Reds"
    )

    fig.update_traces(
        texttemplate="%{text:.2f}%",
        textposition="outside"
    )

    fig.update_layout(
        template="plotly_white",
        coloraxis_showscale=False,
        height=450
    )

    return fig


# ==========================================================
# Scenario Analysis
# ==========================================================

def plot_scenario(scenario):

    fig = px.line(
        scenario,
        x="Target Route OTD",
        y="Estimated Overall OTD",
        markers=True,
        title="Scenario Analysis"
    )

    fig.update_layout(
        template="plotly_white",
        xaxis_title="Target Route OTD (%)",
        yaxis_title="Estimated Overall OTD (%)",
        height=450
    )

    return fig


# ==========================================================
# Business Impact
# ==========================================================

def plot_business_impact(business):

    fig = px.bar(
        business,
        x="Scenario",
        y="Monthly Saving",
        color="Monthly Saving",
        text="Monthly Saving",
        title="Business Impact Simulation",
        color_continuous_scale="Blues"
    )

    fig.update_traces(
        texttemplate="NT$ %{text:,.0f}",
        textposition="outside"
    )

    fig.update_layout(
        template="plotly_white",
        coloraxis_showscale=False,
        xaxis_title="Scenario",
        yaxis_title="Monthly Saving (NTD)",
        height=450
    )

    return fig

