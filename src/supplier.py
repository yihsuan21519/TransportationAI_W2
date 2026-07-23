# ==========================================================
# Supplier Evaluation Engine
# Smart Logistics AI Project
# ==========================================================

from pathlib import Path
import numpy as np
import pandas as pd


# ==========================================================
# Load Data
# ==========================================================

def load_supplier_data(data_dir="../data/raw"):

    data_dir = Path(data_dir)

    purchase = pd.read_csv(
        data_dir / "purchase.csv",
        parse_dates=["下單日"]
    )

    receipt = pd.read_csv(
        data_dir / "receipt.csv",
        parse_dates=["實際到貨"]
    )

    sales = pd.read_csv(
        data_dir / "sales.csv",
        parse_dates=["出貨日"]
    )

    return purchase, receipt, sales


# ==========================================================
# Purchase + Receipt
# ==========================================================

def build_purchase_receipt(
    purchase,
    receipt
):

    pr = purchase.merge(

        receipt,

        on=["採購單號","SKU"],

        how="left",

        indicator=True,

        validate="1:1"

    )

    return pr

# ==========================================================
# Sales Summary
# ==========================================================

def build_sales_summary(sales):

    sales = sales.copy()

    sales["月份"] = sales["出貨日"].dt.month

    sales_hist = sales[
        sales["月份"].isin([6,7,8])
    ]

    sales_sep = sales[
        sales["月份"]==9
    ]

    monthly_sales = (

        sales_hist

        .groupby(

            ["SKU","月份"],

            as_index=False

        )

        .agg(

            月銷量=("出貨量","sum")

        )

    )

    avg_sales = (

        monthly_sales

        .groupby(

            "SKU",

            as_index=False

        )

        .agg(

            前三月平均銷量=("月銷量","mean")

        )

    )

    sku_sales_sep = (

        sales_sep

        .groupby(

            "SKU",

            as_index=False

        )

        .agg(

            九月銷量=("出貨量","sum"),
            九月訂單數=("銷售單號","count")

        )

    )

    return avg_sales, sku_sales_sep

# ==========================================================
# Supplier Dataset
# ==========================================================

def build_supplier_dataset(data_dir="../data/raw"):

    purchase, receipt, sales = load_supplier_data(
        data_dir
    )

    pr = build_purchase_receipt(
        purchase,
        receipt
    )

    avg_sales, sku_sales_sep = build_sales_summary(
        sales
    )

    full = (

        pr

        .merge(

            sku_sales_sep,

            on="SKU",

            how="left",

            validate="m:1"

        )

        .merge(

            avg_sales,

            on="SKU",

            how="left",

            validate="m:1"

        )

    )

    cols = [
        "九月銷量",
        "九月訂單數",
        "前三月平均銷量"
    ]

    full[cols] = full[cols].fillna(0)

    # 建立供應商評分表
    full, supplier_summary = build_supplier_scorecard(full)

    return full, supplier_summary

# ==========================================================
# Lead Time Engine
# ==========================================================

def calculate_supplier_metrics(full):

    df = full.copy()

    # ------------------------------------------------------
    # Actual Lead Time
    # ------------------------------------------------------

    df["Actual LT"] = (
        df["實際到貨"] - df["下單日"]
    ).dt.days

    # ------------------------------------------------------
    # Supplier Summary
    # ------------------------------------------------------

    supplier = (

        df

        .groupby("供應商", as_index=False)

        .agg(

            採購次數=("採購單號","count"),

            平均單價=("單價","mean"),

            平均實際LT=("Actual LT","mean"),

            LT_Variance=("Actual LT","std"),

            品質不良率=("品質旗標","mean")

        )

    )

    supplier["LT_Variance"] = supplier["LT_Variance"].fillna(0)

    supplier["品質不良率"] = (
        supplier["品質不良率"] * 100
    )

    return df, supplier

# ==========================================================
# Supplier Score Engine
# ==========================================================

def build_supplier_scorecard(full):

    full, supplier = calculate_supplier_metrics(full)

    # ---------------- Delivery ----------------

    supplier["Delivery Score"] = np.select(

        [

            (supplier["平均實際LT"]<=12) &
            (supplier["LT_Variance"]<=0.20),

            (supplier["平均實際LT"]<=15) &
            (supplier["LT_Variance"]<=0.30),

            (supplier["平均實際LT"]<=18),

            (supplier["平均實際LT"]<=21)

        ],

        [5,4,3,2],

        default=1

    )

    # ---------------- Quality ----------------

    supplier["Quality Score"] = np.select(

        [

            supplier["品質不良率"]==0,

            supplier["品質不良率"]<=2,

            supplier["品質不良率"]<=4,

            supplier["品質不良率"]<=6

        ],

        [5,4,3,2],

        default=1

    )

    # ---------------- Cost ----------------

    supplier["Cost Rank"] = (
        supplier["平均單價"]
        .rank(method="dense")
    )

    supplier["Cost Score"] = (
        6-supplier["Cost Rank"]
    ).clip(1,5)

    # ---------------- Total Score ----------------

    supplier["Total Score"] = (

        supplier["Delivery Score"]*0.5 +

        supplier["Quality Score"]*0.3 +

        supplier["Cost Score"]*0.2

    ).round(2)

    supplier["Supplier Grade"] = np.select(

        [

            supplier["Total Score"]>=4.5,

            supplier["Total Score"]>=3.5,

            supplier["Total Score"]>=2.5

        ],

        [

            "A",

            "B",

            "C"

        ],

        default="D"

    )

    supplier["Action"] = np.select(

        [

            supplier["Supplier Grade"]=="A",

            supplier["Supplier Grade"]=="B",

            supplier["Supplier Grade"]=="C"

        ],

        [

            "建立長期合作",

            "維持合作並定期比價",

            "建立第二供應來源"

        ],

        default="建議半年內逐步汰換"

    )

    supplier = supplier.sort_values(

        "Total Score",

        ascending=False

    ).reset_index(drop=True)

    supplier.insert(

        0,

        "Rank",

        range(1,len(supplier)+1)

    )

    return full, supplier

# ==========================================================
# Executive Summary
# ==========================================================

def executive_supplier_summary(supplier):

    avg_score = supplier["Total Score"].mean()
    avg_lt = supplier["平均實際LT"].mean()
    avg_quality = supplier["品質不良率"].mean()

    grade = supplier["Supplier Grade"].value_counts().to_dict()

    summary = (
        f"供應商平均評分 {avg_score:.2f} 分，"
        f"平均 Lead Time {avg_lt:.1f} 天，"
        f"平均品質不良率 {avg_quality:.2f}%。"
        "建議優先改善交期變異與品質異常供應商，建立第二供應來源以降低供應風險。"
    )

    kpi = {
        "Supplier": supplier["供應商"].nunique(),
        "Average Score": round(avg_score,2),
        "Average LT": round(avg_lt,1),
        "Quality Rate": round(avg_quality,2),
        "Grade": grade
    }

    return {"Summary":summary,"KPI":kpi}

# ==========================================================
# Supplier Scenario
# ==========================================================

def supplier_scenario(supplier):

    scenario = pd.DataFrame({

        "Scenario":[
            "🟢 Optimistic",
            "🟡 Expected",
            "🔴 Do Nothing"
        ],

        "Description":[
            "高風險供應商改善交期並建立第二供應來源",
            "持續季度評估 Delivery / Quality / Cost",
            "維持目前供應商配置"
        ],

        "Benefit":[
            "降低供應中斷風險",
            "維持供應穩定",
            "交期與品質風險持續增加"
        ],

        "Action":[
            "Supplier Development",
            "Quarterly Review",
            "No Action"
        ]

    })

    return scenario