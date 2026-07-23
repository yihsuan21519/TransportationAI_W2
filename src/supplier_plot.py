# ==========================================================
# Supplier Matrix
# ==========================================================

import plotly.express as px
import plotly.graph_objects as go

def plot_supplier_matrix(supplier):

    fig = px.scatter(
        supplier,
        x="平均實際LT",
        y="品質不良率",
        size="採購次數",
        color="Supplier Grade",
        hover_name="供應商",
        text="供應商",
        color_discrete_map={
            "A":"#2ECC71",
            "B":"#3498DB",
            "C":"#F39C12",
            "D":"#E74C3C"
        },
        title="Supplier Performance Matrix"
    )

    fig.update_traces(
        textposition="top center",
        marker=dict(line=dict(width=1,color="black"))
    )

    fig.update_layout(
        template="plotly_white",
        height=600
    )

    return fig

# ==========================================================
# Supplier Ranking
# ==========================================================

def plot_supplier_bar(supplier):

    fig = px.bar(
        supplier.sort_values("Total Score"),
        x="Total Score",
        y="供應商",
        orientation="h",
        color="Supplier Grade",
        text="Total Score",
        color_discrete_map={
            "A":"#2ECC71",
            "B":"#3498DB",
            "C":"#F39C12",
            "D":"#E74C3C"
        },
        title="Supplier Score Ranking"
    )

    fig.update_traces(
        texttemplate="%{text:.2f}",
        textposition="outside"
    )

    fig.update_layout(
        template="plotly_white",
        height=500
    )

    return fig

# ==========================================================
# Supplier Radar
# ==========================================================

def plot_supplier_radar(supplier, supplier_name):

    row = supplier[
        supplier["供應商"]==supplier_name
    ].iloc[0]

    categories=[
        "Delivery",
        "Quality",
        "Cost"
    ]

    values=[
        row["Delivery Score"],
        row["Quality Score"],
        row["Cost Score"]
    ]

    fig = go.Figure()

    fig.add_trace(

        go.Scatterpolar(

            r=values+[values[0]],

            theta=categories+[categories[0]],

            fill="toself",

            name=supplier_name

        )

    )

    fig.update_layout(

        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0,5]
            )
        ),

        template="plotly_white",

        height=500

    )

    return fig

# ==========================================================
# Lead Time Box Plot
# ==========================================================

def plot_lt_box(full):

    fig = px.box(
        full,
        x="供應商",
        y="Actual LT",
        color="供應商",
        points="outliers",
        title="Lead Time Distribution"
    )

    fig.update_layout(
        template="plotly_white",
        height=500,
        showlegend=False,
        xaxis_title="Supplier",
        yaxis_title="Actual Lead Time (Days)"
    )

    return fig

# ==========================================================
# Supplier Heatmap
# ==========================================================

def plot_supplier_heatmap(supplier):

    score = supplier[
        [
            "供應商",
            "Delivery Score",
            "Quality Score",
            "Cost Score",
            "Total Score"
        ]
    ].set_index("供應商")

    fig = px.imshow(
        score,
        text_auto=".2f",
        color_continuous_scale="YlGnBu",
        aspect="auto",
        title="Supplier Score Heatmap"
    )

    fig.update_layout(
        template="plotly_white",
        height=500
    )

    return fig

# ==========================================================
# Supplier Grade Distribution
# ==========================================================

def plot_supplier_grade(supplier):

    grade = (
        supplier["Supplier Grade"]
        .value_counts()
        .reset_index()
    )

    grade.columns = ["Grade","Count"]

    fig = px.pie(
        grade,
        names="Grade",
        values="Count",
        hole=0.55,
        color="Grade",
        color_discrete_map={
            "A":"#2ECC71",
            "B":"#3498DB",
            "C":"#F39C12",
            "D":"#E74C3C"
        },
        title="Supplier Grade Distribution"
    )

    fig.update_layout(
        template="plotly_white",
        height=450
    )

    return fig