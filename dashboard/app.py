
import streamlit as st
import pandas as pd
import altair as alt
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

orders = pd.read_csv(
    BASE_DIR / "data" / "processed" / "cleaned_orders.csv"
)
experiment = pd.read_csv(
    BASE_DIR / "data" / "raw" / "experiment_assignment.csv"
)

orders = orders.merge(
    experiment[["customer_id", "experiment_group"]],
    on="customer_id",
    how="left"
)

# Create a separate datetime column
orders["created_at_ist"] = pd.Series(
    pd.NaT,
    index=orders.index,
    dtype="datetime64[ns]"
)

# Convert app timestamps (IST)
app_mask = orders["source_system"] == "app"

orders.loc[app_mask, "created_at_ist"] = pd.to_datetime(
    orders.loc[app_mask, "created_at"],
    errors="coerce"
)

# Convert legacy POS timestamps (UTC to IST)
legacy_mask = orders["source_system"] == "legacy_pos"

legacy_time = pd.to_datetime(
    orders.loc[legacy_mask, "created_at"],
    utc=True,
    errors="coerce"
)

orders.loc[legacy_mask, "created_at_ist"] = (
    legacy_time.dt.tz_convert("Asia/Kolkata")
    .dt.tz_localize(None)
)

orders = orders.drop(columns=["created_at"])
orders = orders.rename(columns={"created_at_ist": "created_at"})

# Page configuration
st.set_page_config(
    page_title="Zippto Night Owl Analytics",
    page_icon="🌙",
    layout="wide"
)

# Dashboard title
st.title("🌙 Zippto Night Owl Analytics")

st.subheader("Night Order and Unit Economics Dashboard")

st.write(
    "An interactive dashboard to analyze night orders, "
    "delivery performance, contribution margins and customer behavior."
)
st.divider()

st.header("Dashboard Filters")

# -----------------------------------------
# PREPARE WEEK AND HOUR COLUMNS
# -----------------------------------------

launch_date = pd.Timestamp("2026-09-28 00:00:00")

orders["week"] = (
    orders["created_at"]
    .dt.to_period("W")
    .astype(str)
)

orders["hour_band"] = np.where(
    orders["created_at"].dt.hour.between(0, 3),
    "Night",
    "Day"
)

# Only show weeks from launch onwards
launch_orders = orders[
    orders["created_at"] >= launch_date
]

available_weeks = sorted(
    launch_orders["week"].dropna().unique().tolist()
)

# -----------------------------------------
# DASHBOARD FILTERS
# -----------------------------------------

col1, col2, col3, col4 = st.columns(4)

with col1:
    selected_city = st.selectbox(
        "City",
        ["All"] + sorted(
            orders["city"].dropna().unique().tolist()
        )
    )

with col2:
    selected_hour = st.selectbox(
        "Hour Band",
        ["All", "Day", "Night"]
    )

with col3:
    selected_week = st.selectbox(
        "Week",
        ["All"] + available_weeks
    )

with col4:
    selected_group = st.selectbox(
        "Experiment Group",
        ["All", "control", "free_delivery"]
    )

# -----------------------------------------
# APPLY DASHBOARD FILTERS
# -----------------------------------------

filtered_orders = orders[
    orders["created_at"] >= launch_date
].copy()

if selected_city != "All":
    filtered_orders = filtered_orders[
        filtered_orders["city"] == selected_city
    ]

if selected_hour != "All":
    filtered_orders = filtered_orders[
        filtered_orders["hour_band"] == selected_hour
    ]

if selected_week != "All":
    filtered_orders = filtered_orders[
        filtered_orders["week"] == selected_week
    ]

if selected_group != "All":
    filtered_orders = filtered_orders[
        filtered_orders["experiment_group"] == selected_group
    ]

# -----------------------------------------
# END DASHBOARD FILTERS
# -----------------------------------------

st.divider()

st.success("Welcome to the Zippto Night Owl Analytics Dashboard!")

st.divider()

st.header("Business Overview")

col1, col2, col3, col4 = st.columns(4)

# Calculate filtered KPI values

delivered = filtered_orders[
    filtered_orders["status"].astype(str).str.strip().str.upper() == "DELIVERED"
]

total_delivered = len(delivered)

test_mask = (
    delivered["is_test"]
    .astype(str)
    .str.strip()
    .str.lower()
    .isin(["true", "1", "yes"])
)

night_delivered = delivered[
    delivered["hour_band"] == "Night"
]

night_share = (
    len(night_delivered) / total_delivered * 100
    if total_delivered > 0 else 0
)

night_aov = (
    night_delivered["gmv"].sum() / len(night_delivered)
    if len(night_delivered) > 0 else 0
)

# Updated fully-loaded night contribution margin per order
city_night_cm = {
    "Hyderabad": -53.96,
    "Gurugram": -52.41,
    "Mumbai": -10.43,
    "Bengaluru": -2.68
}

if selected_hour == "Day":
    night_cm_display = "N/A"
elif selected_week != "All" or selected_group != "All":
    night_cm_display = "N/A"
else:
    night_cm_display = f"₹{city_night_cm.get(selected_city, -22.78):.2f}"

col1.metric("Total Delivered Orders", f"{total_delivered:,}")
col2.metric("Night Order Share", f"{night_share:.2f}%")
col3.metric("Night Average Order Value", f"₹{night_aov:.2f}")
col4.metric("Night Contribution Margin", night_cm_display)

st.divider()

st.header("Day vs Night Orders")

# Actual order counts
day_orders = 144383
night_orders = 29343

values = [day_orders, night_orders]
colors = ["#668F20", "#E0506D"]

# Create 3D-style doughnut chart
fig, ax = plt.subplots(figsize=(2.3, 2.3))

fig.patch.set_facecolor("#F5F0E6")
ax.set_facecolor("#F5F0E6")

# Create thickness effect
for offset in np.linspace(-0.12, -0.02, 8):
    ax.pie(
        values,
        radius=1,
        startangle=90,
        counterclock=False,
        colors=colors,
        wedgeprops={
            "width": 0.35,
            "edgecolor": "#F5F0E6"
        },
        center=(0, offset)
    )

wedges, _ = ax.pie(
    values,
    radius=1,
    startangle=90,
    counterclock=False,
    colors=colors,
    wedgeprops={
        "width": 0.35,
        "edgecolor": "white",
        "linewidth": 2
    }
)

total_orders = day_orders + night_orders

day_percentage = day_orders / total_orders * 100
night_percentage = night_orders / total_orders * 100

# Centre text
ax.text(
    0, 0.10,
    f"{total_orders:,}",
    ha="center",
    va="center",
    fontsize=5,
    fontweight="bold",
    color="#54252D"
)

ax.text(
    0, -0.12,
    "TOTAL ORDERS",
    ha="center",
    fontsize=6,
    color="#795548"
)

# Legend
ax.legend(
    wedges,
    [
        f"Day  {day_orders:,} ({day_percentage:.2f}%)",
        f"Night  {night_orders:,} ({night_percentage:.2f}%)"
    ],
    loc="lower center",
    bbox_to_anchor=(0.5, -0.08),
    ncol=2,
    frameon=False,
    fontsize=7
)

ax.set_title(
    "Day vs Night Orders",
    fontsize=11,
    fontweight="bold",
    color="#722F37",
    pad=20
)

ax.set_aspect("equal")
ax.axis("off")

col1, col2, col3 = st.columns([1, 2, 1])

with col2:
    st.pyplot(fig, use_container_width=False, width=150)

plt.close(fig)

st.divider()

st.header("Day vs Night Average Order Value")

aov_data = pd.DataFrame({
    "Period": ["Day", "Night"],
    "Average Order Value": [575.30, night_aov]
})

aov_chart = alt.Chart(aov_data).mark_bar().encode(
    x=alt.X(
        "Period",
        title="Order Period",
        axis=alt.Axis(labelFontSize=13, titleFontSize=13)
    ),
    y=alt.Y(
        "Average Order Value",
        title="Average Order Value (₹)",
        axis=alt.Axis(labelFontSize=13, titleFontSize=13)
    ),
    color=alt.Color(
        "Period",
        scale=alt.Scale(
            domain=["Day", "Night"],
            range=["#ADD8E6", "#7C66AF"]
        ),
        legend=None
    ),
    tooltip=["Period", "Average Order Value"]
)

st.altair_chart(aov_chart, use_container_width=True)

st.divider()

st.header("On-time Delivery Performance")

# Delivery performance values
day_ontime = 66.58
night_ontime = 80.31

# Gauge settings
gauge_colors = ["#D4AF37", "#C62828"]
gauge_values = [day_ontime, night_ontime]
gauge_labels = ["Day", "Night"]

fig, axes = plt.subplots(1, 2, figsize=(4, 2.3))

fig.patch.set_facecolor("#F5F0E6")

for ax, value, label, color in zip(
    axes, gauge_values, gauge_labels, gauge_colors
):
    ax.set_facecolor("#F5F0E6")

    # 3D-style depth layers
    for offset in np.linspace(-0.12, -0.02, 8):
        ax.pie(
            [value, 100 - value],
            radius=1,
            startangle=90,
            counterclock=False,
            colors=[color, "#E8E3DA"],
            wedgeprops={"width": 0.28, "edgecolor": "#F5F0E6"},
            center=(0, offset)
        )

    # Main gauge ring
    ax.pie(
        [value, 100 - value],
        radius=1,
        startangle=90,
        counterclock=False,
        colors=[color, "#E8E3DA"],
        wedgeprops={
            "width": 0.28,
            "edgecolor": "#FFFFFF",
            "linewidth": 1
        }
    )

    ax.text(
        0, 0,
        f"{value:.2f}%",
        ha="center",
        va="center",
        fontsize=10,
        fontweight="bold",
        color="#54252D"
    )

    ax.set_title(
        label,
        fontsize=10,
        color="#722F37",
        pad=8
    )

    ax.set_aspect("equal")
    ax.axis("off")

plt.tight_layout(pad=1)

col1, col2, col3 = st.columns([1, 2, 1])

with col2:
    st.pyplot(fig, use_container_width=False, width=400)

plt.close(fig)

st.divider()

st.header("Day vs Night Contribution Margin")

# Updated contribution margin per order
day_cm = 97.17
night_cm = -22.78

values = [abs(day_cm), abs(night_cm)]
colors = ["#FF600A", "#000080"]

fig, axes = plt.subplots(1, 2, figsize=(4, 2.3))
fig.patch.set_facecolor("#F5F0E6")

for ax, value, label, color, sign in zip(
    axes,
    values,
    ["Day", "Night"],
    colors,
    ["+", "-"]
):
    ax.set_facecolor("#F5F0E6")

    # Create 3D-style depth
    for offset in np.linspace(-0.12, -0.02, 8):
        ax.pie(
            [value, 100 - value],
            radius=1,
            startangle=90,
            counterclock=False,
            colors=[color, "#E8E3DA"],
            wedgeprops={"width": 0.28, "edgecolor": "#F5F0E6"},
            center=(0, offset)
        )

    # Main doughnut
    wedges, _ = ax.pie(
        [value, 100 - value],
        radius=1,
        startangle=90,
        counterclock=False,
        colors=[color, "#E8E3DA"],
        wedgeprops={"width": 0.28, "edgecolor": "white"},
        center=(0, 0)
    )

    ax.text(
        0, 0,
        f"{sign}₹{value:.2f}",
        ha="center",
        va="center",
        fontsize=10,
        fontweight="bold",
        color="#54252D"
    )

    ax.set_title(
        label,
        fontsize=11,
        color="#722F37",
        pad=8
    )

    ax.set_aspect("equal")
    ax.axis("off")

plt.tight_layout(pad=1)

col1, col2, col3 = st.columns([1, 2, 1])

with col2:
    st.pyplot(fig, use_container_width=False, width=400)

plt.close(fig)

st.divider()

st.header("City-wise Night Contribution Margin")

# Updated city contribution margins
city_data = pd.DataFrame({
    "City": ["Hyderabad", "Gurugram", "Mumbai", "Bengaluru"],
    "Contribution Margin": [-53.96, -52.41, -10.43, -2.68],
    "Color": ["#C98FEA", "#F59FC0", "#FBBB6C", "#98ED85"]
})

fig, ax = plt.subplots(figsize=(6, 3.5))
fig.patch.set_facecolor("#F5F0E6")
ax.set_facecolor("#F5F0E6")

y_positions = np.arange(len(city_data))

# 3D-style depth layer
for i, row in city_data.iterrows():
    ax.barh(
        i - 0.07,
        row["Contribution Margin"],
        height=0.35,
        color="#B5AFA5",
        alpha=0.65
    )

# Main pastel bars
bars = ax.barh(
    y_positions,
    city_data["Contribution Margin"],
    height=0.35,
    color=city_data["Color"],
    edgecolor="white",
    linewidth=1.5
)

# Values
for i, value in enumerate(city_data["Contribution Margin"]):
    ax.text(
        value - 1,
        i,
        f"-₹{abs(value):.2f}",
        va="center",
        ha="right",
        fontsize=10,
        fontweight="bold",
        color="#795548"
    )

ax.set_yticks(y_positions)
ax.set_yticklabels(city_data["City"], fontsize=11)

ax.set_xlabel(
    "Contribution Margin per Order (₹)",
    fontsize=11
)

ax.set_xlim(-65, 0)
ax.axvline(0, color="#795548", linewidth=1)

ax.invert_yaxis()
ax.grid(axis="x", alpha=0.15)
ax.set_axisbelow(True)

for spine in ax.spines.values():
    spine.set_visible(False)

plt.tight_layout()

col1, col2, col3 = st.columns([1, 2, 1])

with col2:
    st.pyplot(fig, use_container_width=False, width=500)

plt.close(fig)

st.divider()

st.header("Night Customer Retention")

st.html("""
<div style="
    border: 12px solid transparent;
    border-radius: 22px;
    padding: 18px;
    background:
        linear-gradient(#F5F0E6, #F5F0E6) padding-box,
        conic-gradient(
            from 270deg,
            #FF5E62 0%,
            #FF9966 45%,
            #FFD166 85.72%,
            #A7A9AC 85.72%,
            #A7A9AC 100%
        ) border-box;
    max-width: 650px;
    margin: auto;
">
    <div style="text-align:center; font-size:20px;
                font-weight:600; color:#795548;">
        Night Customer Retention
    </div>

    <div style="text-align:center; margin:18px 0;">
        <div style="font-size:38px; font-weight:bold; color:#F07850;">
            85.72%
        </div>
        <div style="font-size:19px; letter-spacing:1px; color:#795548;">
            REPEAT RATE
        </div>
    </div>

    <div style="display:flex; justify-content:space-around;
                text-align:center; margin-top:20px;">
        <div>
            <div style="font-size:20px; color:#795548;">
                Repeat Customers
            </div>
            <div style="font-size:20px; font-weight:bold; color:#795548;">
                7,687
            </div>
        </div>
        <div>
            <div style="font-size:20px; color:#795548;">
                One-time Customers
            </div>
            <div style="font-size:20px; font-weight:bold; color:#795548;">
                1,281
            </div>
        </div>
    </div>
</div>
""")

st.divider()

st.header("Day vs Night Refund Rate")

# Refund rate values
day_refund = 1.81
night_refund = 2.72

fig, ax = plt.subplots(figsize=(6.3, 3.3))

fig.patch.set_facecolor("#F5F0E6")
ax.set_facecolor("#F5F0E6")

# 3D-style connecting line
for offset in np.linspace(-0.08, -0.02, 5):
    ax.plot(
        [1, 2],
        [day_refund + offset, night_refund + offset],
        color="#A8A58F",
        linewidth=5,
        alpha=0.25,
        solid_capstyle="round"
    )

ax.plot(
    [1, 2],
    [day_refund, night_refund],
    color="#B9B5A9",
    linewidth=5,
    solid_capstyle="round",
    zorder=2
)

# 3D silver marker for Day
for size in range(24, 16, -2):
    ax.scatter(
        1, day_refund,
        s=size**2,
        color="#777B80",
        zorder=2
    )

ax.scatter(
    1, day_refund,
    s=17**2,
    color="#A7A9AC",
    edgecolors="white",
    linewidth=1.5,
    zorder=3
)

# 3D matcha green marker for Night
for size in range(24, 16, -2):
    ax.scatter(
        2, night_refund,
        s=size**2,
        color="#8EAC69",
        zorder=3
    )

ax.scatter(
    2, night_refund,
    s=17**2,
    color="#94AD67",
    edgecolors="white",
    linewidth=1.5,
    zorder=4
)

# Percentage labels
ax.text(
    1, day_refund + 0.25,
    "1.81%",
    ha="center",
    fontsize=12,
    fontweight="bold",
    color="#795548"
)

ax.text(
    2, night_refund + 0.25,
    "2.72%",
    ha="center",
    fontsize=12,
    fontweight="bold",
    color="#795548"
)

# Day and Night labels
ax.text(1, day_refund - 0.38, "DAY",
        ha="center", fontsize=10, color="#795548")

ax.text(2, night_refund - 0.38, "NIGHT",
        ha="center", fontsize=10, color="#795548")

ax.set_xlim(0.5, 2.5)
ax.set_ylim(1.1, 3.3)

ax.axis("off")

plt.tight_layout()

col1, col2, col3 = st.columns([0.5, 3, 0.5])

with col2:
    st.pyplot(fig, use_container_width=True)

plt.close(fig)

st.markdown(
    "<p style='text-align:center; color:#795548; font-size:20px; "
    "font-weight:bold;'>Difference: +0.91 percentage points</p>",
    unsafe_allow_html=True
)

st.divider()

st.header("Night Free-Delivery Experiment Impact")

from mpl_toolkits.mplot3d import Axes3D

# Experiment results
control_value = 0.65
free_delivery_value = 0.75
lift = 14.85

# Create 3D figure
fig = plt.figure(figsize=(7, 2.5))
ax = fig.add_subplot(111, projection="3d")

fig.patch.set_facecolor("#F5F0E6")
ax.set_facecolor("#F5F0E6")

# 3D rising arrow
ax.quiver(
    0, 0, 0,
    2, 0, 1,
    color="#50C878",
    linewidth=9,
    arrow_length_ratio=0.18
)

# Golden yellow arrow tip
ax.scatter(
    2, 0, 1,
    color="#D4AF37",
    s=180,
    depthshade=True
)

# Control and Free Delivery labels
ax.text(
    0, 0, -0.25,
    "CONTROL\n0.65",
    color="#795548",
    fontsize=8,
    ha="center",
    fontweight="bold"
)

ax.text(
    2, 0, 1.2,
    "FREE DELIVERY\n0.75",
    color="#795548",
    fontsize=8,
    ha="center",
    fontweight="bold"
)

# Lift percentage
ax.text(
    1, 0, 1.85,
    "+14.85% LIFT",
    color="#D4AF37",
    fontsize=10,
    ha="center",
    fontweight="bold"
)

ax.set_xlim(-0.5, 2.5)
ax.set_ylim(-0.5, 0.5)
ax.set_zlim(-0.0, 1.6)

ax.view_init(elev=20, azim=-65)
ax.axis("off")

plt.tight_layout()

# Center the chart
col1, col2, col3 = st.columns([0.5, 3, 0.5])

with col2:
    st.pyplot(fig, use_container_width=True)

plt.close(fig)

st.divider()

st.header("City-wise Net GMV Comparison")

# Updated net GMV values, in crore rupees
cities = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]

gmv_values = [
    3.211988875,
    2.916102459,
    1.701391402,
    1.681298089
]

colors = [
    "#D4AF37",
    "#722F37",
    "#795548",
    "#A7A9AC"
]

fig = plt.figure(figsize=(8, 4.2))
ax = fig.add_subplot(111, projection="3d")

fig.patch.set_facecolor("#F5F0E6")
ax.set_facecolor("#F5F0E6")

x_positions = [0, 1.5, 3, 4.5]

# Draw podium blocks and values
for i in range(4):
    x = x_positions[i]
    height = gmv_values[i]

    ax.bar3d(
        x, 0, 0.12,
        0.85, 0.85, height,
        color=colors[i],
        shade=True,
        edgecolor="#FFFFFF",
        linewidth=0.5
    )

ax.set_xlim(-0.5, 5.8)
ax.set_ylim(-0.5, 1.5)
ax.set_zlim(0, 4.1)

ax.view_init(elev=25, azim=-55)
ax.axis("off")

plt.tight_layout()

col1, col2, col3 = st.columns([0.5, 3, 0.5])

with col2:
    st.pyplot(fig, use_container_width=True)

plt.close(fig)

# City names and GMV values below the 3D chart
label_cols = st.columns(4)

for i, col in enumerate(label_cols):
    with col:
        st.markdown(
            f"""
            <div style="
                text-align:center;
                background-color:#FFFFFF;
                border-top:4px solid {colors[i]};
                border-radius:0 0 12px 12px;
                padding:12px 5px;
                margin-top:-5px;
            ">
                <div style="color:#795548; font-size:13px; font-weight:bold;">
                    {cities[i]}
                </div>
                <div style="color:#795548; font-size:17px; font-weight:bold; margin-top:6px;">
                    ₹{gmv_values[i]:.2f} Cr
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

st.divider()

st.header("Data Cleaning & Quality Summary")

st.html("""
<div style="
    display: flex;
    gap: 18px;
    width: 100%;
    margin: 20px auto;
    font-family: sans-serif;
">

    <div style="
        flex: 1;
        background: #F2E6C9;
        border: 2px solid #59633A;
        border-bottom: 9px solid #3F4A24;
        border-radius: 18px;
        padding: 24px 12px;
        text-align: center;
        box-shadow: 0 5px 12px #59633A30;
    ">
        <div style="font-size: 34px;">📄</div>
        <div style="
            font-size: 38px;
            font-weight: bold;
            color: #263313;
            margin: 12px 0;
        ">3,702</div>
        <div style="
            background: #66713A;
            color: white;
            padding: 10px;
            border-radius: 9px;
            font-weight: bold;
        ">Duplicate Rows Removed</div>
        <div style="color: #59633A; margin-top: 12px;">Q10</div>
    </div>

    <div style="
        flex: 1;
        background: #F2E6C9;
        border: 2px solid #59633A;
        border-bottom: 9px solid #3F4A24;
        border-radius: 18px;
        padding: 24px 12px;
        text-align: center;
        box-shadow: 0 5px 12px #59633A30;
    ">
        <div style="font-size: 34px;">🕒</div>
        <div style="
            font-size: 38px;
            font-weight: bold;
            color: #263313;
            margin: 12px 0;
        ">102,224</div>
        <div style="
            background: #66713A;
            color: white;
            padding: 10px;
            border-radius: 9px;
            font-weight: bold;
        ">UTC Timestamp Rows</div>
        <div style="color: #59633A; margin-top: 12px;">Q11</div>
    </div>

</div>
""")
