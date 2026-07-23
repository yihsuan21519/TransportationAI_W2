# ==========================================================
# Warehouse Analysis Engine
# Smart Logistics AI Project
# ==========================================================

import pandas as pd
import numpy as np
import plotly.express as px


# ==========================================================
# Load Data
# ==========================================================

def load_warehouse_data(csv_path):

    df = pd.read_csv(csv_path, encoding="utf-8-sig")

    return df


# ==========================================================
# ABC Analysis
# ==========================================================

def abc_analysis(
    df,
    qty_col="數量",
    sku_col="SKU"
):

    abc = (
        df.groupby(sku_col)[qty_col]
        .sum()
        .reset_index()
    )

    abc = abc.sort_values(
        qty_col,
        ascending=False
    ).reset_index(drop=True)

    abc["累積出貨量"] = abc[qty_col].cumsum()

    total = abc[qty_col].sum()

    abc["累積比例"] = (
        abc["累積出貨量"] / total
    )

    conditions = [
        abc["累積比例"] <= 0.80,
        abc["累積比例"] <= 0.95
    ]

    choices = [
        "A",
        "B"
    ]

    abc["ABC"] = np.select(
        conditions,
        choices,
        default="C"
    )

    return abc


# ==========================================================
# ABC Summary
# ==========================================================

def get_abc_summary(
    abc,
    qty_col="數量"
):

    summary = (
        abc.groupby("ABC")
        .agg(
            SKU數=("SKU","count"),
            總出貨量=(qty_col,"sum")
        )
        .reset_index()
    )

    summary["出貨占比"] = (
        summary["總出貨量"] /
        summary["總出貨量"].sum() *
        100
    )

    return summary.round(2)


# ==========================================================
# Pareto Table
# ==========================================================

def get_pareto_table(
    abc,
    top_n=20
):

    return abc.head(top_n)

# ==========================================================
# Warehouse Layout Engine
# ==========================================================

def generate_priority_table(abc):
    priority = abc.copy().sort_values("數量", ascending=False).reset_index(drop=True)
    priority["Priority"] = range(1, len(priority)+1)
    return priority[["Priority","SKU","ABC","數量"]]

def generate_layout_locations(rows=5, cols=10):

    locations = []

    dock_row = rows + 1
    dock_col = (cols + 1) / 2

    for r in range(rows):

        row_name = chr(ord("A") + r)

        for c in range(1, cols + 1):

            walking_cost = abs(dock_row - (r + 1)) + abs(dock_col - c)

            locations.append({
                "Location": f"{row_name}{c}",
                "Row": row_name,
                "Column": c,
                "WalkingCost": walking_cost
            })

    layout = pd.DataFrame(locations)

    layout = layout.sort_values(
        "WalkingCost"
    ).reset_index(drop=True)

    layout["LocationPriority"] = range(1, len(layout) + 1)

    return layout

def assign_locations(priority_df, layout_df):

    priority = priority_df.copy()

    priority["LocationPriority"] = (
        (priority["Priority"] - 1) // 2
    ) + 1

    warehouse = priority.merge(
        layout_df,
        on="LocationPriority",
        how="left"
    )

    return warehouse

def build_optimized_layout(abc):

    priority = generate_priority_table(abc)

    layout = generate_layout_locations()

    warehouse = assign_locations(
        priority,
        layout
    )

    layout_grid = prepare_layout_grid(
        warehouse
    )

    return warehouse, layout_grid

# ==========================================================
# Current Warehouse Layout
# (High Shipment → Left Top → Right Bottom)
# ==========================================================

def build_current_layout(abc):

    priority = generate_priority_table(abc)

    locations = []

    for r in ["A","B","C","D","E"]:

        for c in range(1,11):

            locations.append({
                "Location":f"{r}{c}",
                "Row":r,
                "Column":c
            })

    layout = pd.DataFrame(locations)

    layout["LocationPriority"] = range(1,51)

    dock_row = 6
    dock_col = 5.5

    layout["WalkingCost"] = (
        abs(dock_row-layout.index//10-1)
        +
        abs(dock_col-(layout["Column"]))
    )

    warehouse = assign_locations(
        priority,
        layout
    )

    layout_grid = prepare_layout_grid(
        warehouse
    )

    return warehouse, layout_grid

# ==========================================================
# Layout Grid (2 SKU / Location)
# ==========================================================

def prepare_layout_grid(warehouse):

    warehouse = warehouse.sort_values("Priority").copy()

    records = []

    for location, group in warehouse.groupby("Location"):

        group = group.sort_values("Priority").reset_index(drop=True)

        row = {
            "Location": location,
            "Row": group.loc[0, "Row"],
            "Column": group.loc[0, "Column"],
            "WalkingCost": group.loc[0, "WalkingCost"]
        }

        # ---------- SKU 1 ----------
        if len(group) >= 1:

            row["SKU1"] = group.loc[0, "SKU"]
            row["ABC1"] = group.loc[0, "ABC"]
            row["Qty1"] = group.loc[0, "數量"]

        else:

            row["SKU1"] = ""
            row["ABC1"] = ""
            row["Qty1"] = 0

        # ---------- SKU 2 ----------
        if len(group) >= 2:

            row["SKU2"] = group.loc[1, "SKU"]
            row["ABC2"] = group.loc[1, "ABC"]
            row["Qty2"] = group.loc[1, "數量"]

        else:

            row["SKU2"] = ""
            row["ABC2"] = ""
            row["Qty2"] = 0

        # ---------- Summary ----------

        row["TotalQty"] = row["Qty1"] + row["Qty2"]

        if "A" in [row["ABC1"], row["ABC2"]]:
            row["DisplayABC"] = "A"

        elif "B" in [row["ABC1"], row["ABC2"]]:
            row["DisplayABC"] = "B"

        else:
            row["DisplayABC"] = "C"

        records.append(row)

    layout_grid = pd.DataFrame(records)

    row_order = ["A","B","C","D","E"]

    layout_grid["Row"] = pd.Categorical(
        layout_grid["Row"],
        categories=row_order,
        ordered=True
    )

    layout_grid = layout_grid.sort_values(
        ["Row","Column"]
    ).reset_index(drop=True)

    return layout_grid



# ==========================================================
# Warehouse KPI Engine
# ==========================================================

def calculate_picking_distance(warehouse, grid_meter=2):

    warehouse = warehouse.copy()

    warehouse["Distance(m)"] = warehouse["WalkingCost"] * grid_meter

    warehouse["Weighted Distance"] = (
        warehouse["Distance(m)"] *
        warehouse["數量"]
    )

    total_qty = warehouse["數量"].sum()

    avg_distance = (
        warehouse["Weighted Distance"].sum() /
        total_qty
    )

    return round(avg_distance, 2)


def calculate_picking_time(
    warehouse,
    grid_meter=2,
    walking_speed=60
):

    warehouse = warehouse.copy()

    warehouse["Distance(m)"] = warehouse["WalkingCost"] * grid_meter

    total_distance = (
        warehouse["Distance(m)"] *
        warehouse["數量"]
    ).sum()

    total_minutes = total_distance / walking_speed

    total_hours = total_minutes / 60

    return round(total_hours, 2)


def warehouse_kpi(
    warehouse,
    grid_meter=2,
    walking_speed=60
):

    avg_distance = calculate_picking_distance(
        warehouse,
        grid_meter
    )

    picking_hour = calculate_picking_time(
        warehouse,
        grid_meter,
        walking_speed
    )

    total_qty = warehouse["數量"].sum()

    return {
        "Average Distance (m)": avg_distance,
        "Picking Time (hr/day)": picking_hour,
        "Total Shipment": int(total_qty),
        "Total SKU": warehouse["SKU"].nunique()
    }


def compare_layout(before, after):

    result = pd.DataFrame({
        "KPI":[
            "Average Picking Distance (m)",
            "Picking Time (hr/day)"
        ],
        "Before":[
            calculate_picking_distance(before),
            calculate_picking_time(before)
        ],
        "After":[
            calculate_picking_distance(after),
            calculate_picking_time(after)
        ]
    })

    result["Improvement (%)"] = (
        (result["Before"]-result["After"])
        / result["Before"] * 100
    ).round(1)

    return result

# ==========================================================
# Warehouse Scenario Analysis
# ==========================================================

def warehouse_scenario(before_layout, after_layout):

    before_distance = calculate_picking_distance(before_layout)
    after_distance = calculate_picking_distance(after_layout)

    before_time = calculate_picking_time(before_layout)
    after_time = calculate_picking_time(after_layout)

    result = pd.DataFrame({
        "KPI":[
            "Average Picking Distance (m)",
            "Picking Time (hr/day)"
        ],
        "Before":[
            before_distance,
            before_time
        ],
        "After":[
            after_distance,
            after_time
        ]
    })

    result["Improvement (%)"] = (
        (result["Before"]-result["After"])
        / result["Before"]*100
    ).round(1)

    return result


def executive_warehouse_summary(before_layout, after_layout):

    scenario = warehouse_scenario(before_layout, after_layout)

    distance_before = scenario.loc[
        scenario["KPI"]=="Average Picking Distance (m)",
        "Before"
    ].iloc[0]

    distance_after = scenario.loc[
        scenario["KPI"]=="Average Picking Distance (m)",
        "After"
    ].iloc[0]

    improve = scenario.loc[
        scenario["KPI"]=="Average Picking Distance (m)",
        "Improvement (%)"
    ].iloc[0]

    summary = (
        f"重新配置 ABC 儲位後，"
        f"平均揀貨距離由 {distance_before:.2f} m "
        f"下降至 {distance_after:.2f} m，"
        f"改善 {improve:.1f}% ，"
        f"可有效降低每日揀貨工時並提升倉儲效率。"
    )

    return {
        "Scenario":scenario,
        "Summary":summary
    }

# ==========================================================
# Visualization Engine
# ==========================================================

def plot_pareto(abc):

    fig = px.bar(
        abc,
        x="SKU",
        y="數量",
        color="ABC",
        title="ABC Pareto Analysis",
        color_discrete_map={
            "A":"#EF553B",
            "B":"#FECB52",
            "C":"#00CC96"
        }
    )

    fig.add_scatter(
        x=abc["SKU"],
        y=abc["累積比例"]*100,
        mode="lines+markers",
        name="Cumulative %",
        yaxis="y2"
    )

    fig.update_layout(
        template="plotly_white",
        height=500,
        yaxis_title="Shipment",
        yaxis2=dict(
            title="Cumulative %",
            overlaying="y",
            side="right",
            range=[0,105]
        )
    )

    return fig

# ==========================================================
# Warehouse Grid Layout
# ==========================================================

import plotly.graph_objects as go

def plot_warehouse_layout(layout_grid):

    color_map = {
        "A": "#E74C3C",   # 紅
        "B": "#F39C12",   # 橘
        "C": "#F7DC6F"    # 黃
    }

    fig = go.Figure()

    for _, row in layout_grid.iterrows():

        x = row["Column"]
        y = 6 - (ord(row["Row"]) - ord("A") + 1)

        color = color_map[row["DisplayABC"]]

        hover = (
            f"<b>Location：</b>{row['Location']}<br>"
            f"<b>Walking Cost：</b>{row['WalkingCost']}<br><br>"

            f"<b>SKU1：</b>{row['SKU1']}<br>"
            f"<b>ABC：</b>{row['ABC1']}<br>"
            f"<b>Qty：</b>{row['Qty1']}<br><br>"

            f"<b>SKU2：</b>{row['SKU2']}<br>"
            f"<b>ABC：</b>{row['ABC2']}<br>"
            f"<b>Qty：</b>{row['Qty2']}"
        )

        fig.add_shape(
            type="rect",
            x0=x-0.45,
            x1=x+0.45,
            y0=y-0.45,
            y1=y+0.45,
            line=dict(color="black", width=1),
            fillcolor=color
        )

        text = (
            f"<b>{row['Location']}</b><br>"
            f"{row['SKU1']}<br>"
            f"{row['SKU2']}"
        )

        fig.add_trace(
            go.Scatter(
                x=[x],
                y=[y],
                mode="text",
                text=[text],
                hovertemplate=hover,
                textfont=dict(size=9, color="black"),
                showlegend=False
            )
        )

    fig.update_xaxes(
        tickmode="array",
        tickvals=list(range(1,11)),
        title="Column",
        range=[0.5,10.5]
    )

    fig.update_yaxes(
        tickmode="array",
        tickvals=[5,4,3,2,1],
        ticktext=["A","B","C","D","E"],
        title="Row",
        range=[0.5,5.5]
    )

    # ==========================================================
    # Golden Zone
    # ==========================================================

    fig.add_shape(
        type="rect",
        x0=4-0.5,
        x1=6+0.5,
        y0=1-0.5,
        y1=2+0.5,
        line=dict(
            color="#0066CC",
            width=3,
            dash="dash"
        ),
        fillcolor="rgba(0,0,0,0)"
    )

    fig.add_annotation(
        x=5,
        y=2.75,
        text="<b>Golden Zone</b>",
        showarrow=False,
        font=dict(
            size=15,
            color="#0066CC"
        )
    )

    # ==========================================================
    # Dock
    # ==========================================================

    fig.add_shape(
        type="rect",
        x0=4,
        x1=7,
        y0=-0.55,
        y1=0.15,
        fillcolor="#666666",
        line=dict(color="black")
    )

    fig.add_annotation(
        x=5.5,
        y=-0.2,
        text="<b>🚚 DOCK</b>",
        showarrow=False,
        font=dict(
            size=16,
            color="white"
        )
    )

    # ==========================================================
    # Warehouse Border
    # ==========================================================

    fig.add_shape(
        type="rect",
        x0=0.5,
        x1=10.5,
        y0=0.5,
        y1=5.5,
        line=dict(
            color="black",
            width=2
        ),
        fillcolor="rgba(0,0,0,0)"
    )

    # ==========================================================
    # Legend
    # ==========================================================

    legend_x = 11.2
    legend_y = 5.2

    legend = [
        ("A Class", "#E74C3C"),
        ("B Class", "#F39C12"),
        ("C Class", "#F7DC6F")
    ]

    for i, (label, color) in enumerate(legend):

        yy = legend_y - i*0.55

        fig.add_shape(
            type="rect",
            x0=legend_x,
            x1=legend_x+0.35,
            y0=yy-0.15,
            y1=yy+0.15,
            fillcolor=color,
            line=dict(color="black")
        )

        fig.add_annotation(
            x=legend_x+0.8,
            y=yy,
            text=label,
            showarrow=False,
            xanchor="left",
            font=dict(size=13)
        )

    fig.update_layout(
        title="Optimized Warehouse Layout",
        template="plotly_white",
        width=1250,
        height=720,
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(l=30,r=30,t=60,b=30)
    )

    return fig

def plot_walking_cost(layout):

    fig = px.scatter(
        layout,
        x="WalkingCost",
        y="數量",
        color="ABC",
        hover_data=["SKU","Location"],
        title="Shipment vs Walking Cost",
        color_discrete_map={
            "A":"red",
            "B":"orange",
            "C":"green"
        }
    )

    fig.update_layout(
        template="plotly_white",
        height=450
    )

    return fig


def plot_kpi_comparison(compare_df):

    fig = px.bar(
        compare_df,
        x="KPI",
        y=["Before","After"],
        barmode="group",
        title="Warehouse KPI Comparison"
    )

    fig.update_layout(
        template="plotly_white",
        height=450
    )

    return fig


def plot_abc_summary(summary):

    fig = px.pie(
        summary,
        names="ABC",
        values="SKU數",
        title="ABC SKU Distribution",
        hole=0.45,
        color="ABC",
        color_discrete_map={
            "A":"#EF553B",
            "B":"#FECB52",
            "C":"#00CC96"
        }
    )

    fig.update_layout(
        template="plotly_white",
        height=450
    )

    return fig

# ==========================================================
# Warehouse Improvement
# ==========================================================

def warehouse_improvement(
    warehouse_before,
    warehouse_after,
    grid_meter=2,
    walking_speed=60
):

    before_distance = calculate_picking_distance(
        warehouse_before,
        grid_meter
    )

    after_distance = calculate_picking_distance(
        warehouse_after,
        grid_meter
    )

    before_time = calculate_picking_time(
        warehouse_before,
        grid_meter,
        walking_speed
    )

    after_time = calculate_picking_time(
        warehouse_after,
        grid_meter,
        walking_speed
    )

    improvement = pd.DataFrame({

        "KPI":[
            "Average Picking Distance (m)",
            "Picking Time (hr/day)"
        ],

        "Before":[
            before_distance,
            before_time
        ],

        "After":[
            after_distance,
            after_time
        ]

    })

    improvement["Improvement (%)"] = (

        (
            improvement["Before"]
            -
            improvement["After"]
        )

        /

        improvement["Before"]

        *100

    ).round(1)

    return improvement


