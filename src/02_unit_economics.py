
import pandas as pd
import numpy as np
from pathlib import Path

# =====================================================
# 1. PROJECT PATHS
# =====================================================

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

# =====================================================
# 2. LOAD DATA
# =====================================================

orders = pd.read_csv(PROCESSED_DIR / "cleaned_orders.csv")
stores = pd.read_csv(RAW_DIR / "stores.csv")
rider_cost = pd.read_csv(RAW_DIR / "cost_rider_by_hour.csv")

cost_sheet = pd.read_json(
    RAW_DIR / "cost_sheet.json",
    typ="series"
)

print("\n========== ZIPTTO UNIT ECONOMICS ==========")
print("Orders loaded:", len(orders))

# =====================================================
# 3. VALIDATE REQUIRED COLUMNS
# =====================================================

required_order_columns = [
    "order_id",
    "store_id",
    "city",
    "source_system",
    "created_at",
    "status",
    "gmv",
    "discount",
    "delivery_fee"
]

missing_columns = [
    col for col in required_order_columns
    if col not in orders.columns
]

if missing_columns:
    raise ValueError(
        f"Missing columns in orders dataset: {missing_columns}"
    )

if "store_id" not in stores.columns or "city" not in stores.columns:
    raise ValueError(
        "stores.csv must contain store_id and city columns."
    )

# =====================================================
# 4. CONVERT TIMESTAMPS TO IST
# =====================================================

orders["created_at_ist"] = pd.NaT

app_mask = orders["source_system"].astype(str).str.lower() == "app"

orders.loc[app_mask, "created_at_ist"] = pd.to_datetime(
    orders.loc[app_mask, "created_at"],
    errors="coerce"
)

legacy_mask = (
    orders["source_system"].astype(str).str.lower()
    == "legacy_pos"
)

legacy_time = pd.to_datetime(
    orders.loc[legacy_mask, "created_at"],
    utc=True,
    errors="coerce"
)

orders.loc[legacy_mask, "created_at_ist"] = (
    legacy_time.dt.tz_convert("Asia/Kolkata")
    .dt.tz_localize(None)
)

orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"],
    errors="coerce"
)

print("\n========== TIMESTAMP VALIDATION ==========")
print("Valid timestamps:", orders["created_at_ist"].notna().sum())
print("Invalid timestamps:", orders["created_at_ist"].isna().sum())

if orders["created_at_ist"].isna().any():
    raise ValueError("Invalid timestamps found. Check timestamp conversion.")

# =====================================================
# 5. FILTER FROM LAUNCH
# =====================================================

launch_date = pd.Timestamp("2026-09-28 00:00:00")

orders_since_launch = orders[
    orders["created_at_ist"] >= launch_date
].copy()

orders_since_launch["hour"] = (
    orders_since_launch["created_at_ist"].dt.hour
)

orders_since_launch["is_night"] = (
    orders_since_launch["hour"].between(0, 3)
)

print("\nOrders since launch:", len(orders_since_launch))

# =====================================================
# 6. Q2: NET GMV BY CITY
# Include delivered GMV and negative refund records.
# =====================================================

print("\n========== Q2: NET GMV BY CITY ==========")

net_gmv_orders = orders_since_launch[
    orders_since_launch["status"].isin(
        ["DELIVERED", "REFUNDED"]
    )
].copy()

city_net_gmv = (
    net_gmv_orders.groupby("city")["gmv"]
    .sum()
    .sort_values(ascending=False)
)

print("\nNet GMV by city (refunds deducted):")
print(city_net_gmv.to_string())

print(
    "\nTotal net GMV:",
    f"₹{city_net_gmv.sum():,.2f}"
)

# =====================================================
# 7. DAY AND NIGHT ORDER ANALYSIS
# =====================================================

print("\n========== DAY VS NIGHT ==========")

delivered = orders_since_launch[
    orders_since_launch["status"] == "DELIVERED"
].copy()

night_orders = delivered[
    delivered["is_night"]
].copy()

day_orders = delivered[
    ~delivered["is_night"]
].copy()

print("Total delivered orders:", len(delivered))
print("Day delivered orders:", len(day_orders))
print("Night delivered orders:", len(night_orders))

night_share = (
    len(night_orders) / len(delivered) * 100
    if len(delivered) else 0
)

print(f"Night order share: {night_share:.2f}%")

# =====================================================
# 8. RIDER COST PREPARATION
# =====================================================

hour_col = next(
    (col for col in rider_cost.columns if "hour" in col.lower()),
    None
)

if hour_col is None:
    raise ValueError("Hour column not found in rider cost file.")

cost_candidates = [
    col for col in rider_cost.columns
    if col != hour_col
    and pd.api.types.is_numeric_dtype(rider_cost[col])
]

if not cost_candidates:
    raise ValueError("Numeric rider cost column not found.")

rider_cost_col = cost_candidates[0]

rider_cost["hour_key"] = pd.to_numeric(
    rider_cost[hour_col],
    errors="coerce"
)

rider_cost = rider_cost.dropna(
    subset=["hour_key"]
).drop_duplicates(
    subset=["hour_key"]
)

delivered["hour_key"] = delivered["hour"]

delivered = delivered.merge(
    rider_cost[["hour_key", rider_cost_col]],
    on="hour_key",
    how="left",
    validate="many_to_one"
)

if delivered[rider_cost_col].isna().any():
    raise ValueError("Missing rider cost values for some orders.")

# =====================================================
# 9. COST ASSUMPTIONS
# =====================================================

gross_margin = float(
    cost_sheet["gross_margin_on_goods"]
)

packaging_cost = float(
    cost_sheet["packaging_cost_per_order"]
)

night_store_cost = float(
    cost_sheet["night_store_cost_per_store_per_night_inr"]
)

print("\n========== COST ASSUMPTIONS ==========")
print(f"Gross margin on goods: {gross_margin:.2%}")
print(f"Packaging cost per order: ₹{packaging_cost:.2f}")
print(f"Night store cost per store-night: ₹{night_store_cost:.2f}")

# =====================================================
# 10. CONTRIBUTION BEFORE FIXED STORE COST
# =====================================================

delivered["cm_before_store_cost"] = (
    gross_margin
    * (delivered["gmv"] - delivered["discount"])
    + delivered["delivery_fee"]
    - delivered[rider_cost_col]
    - packaging_cost
)

# =====================================================
# 11. NIGHT-ENABLED STORES
# =====================================================

night_enabled_col = next(
    (
        col for col in stores.columns
        if col.lower() in ["night_enabled", "is_night_enabled"]
    ),
    None
)

if night_enabled_col is None:
    raise ValueError(
        "Night-enabled store column not found in stores.csv."
    )

night_enabled_stores = stores[
    stores[night_enabled_col]
    .astype(str)
    .str.strip()
    .str.lower()
    .isin(["true", "1", "yes", "y"])
].copy()

night_enabled_stores["city"] = (
    night_enabled_stores["city"]
    .astype(str)
    .str.strip()
    .str.title()
)

number_of_stores = (
    night_enabled_stores["store_id"].nunique()
)

if number_of_stores == 0:
    raise ValueError("No night-enabled stores found.")

# =====================================================
# 12. COUNT CALENDAR NIGHT PERIODS
# Include zero-order store-nights.
# =====================================================

last_timestamp = orders_since_launch["created_at_ist"].max()

if pd.isna(last_timestamp):
    raise ValueError("No valid orders found since launch.")

# The last observed date may have a timestamp after 04:00.
# Only count night periods that have fully elapsed.
last_completed_night = last_timestamp.normalize()

if last_timestamp.hour < 4:
    last_completed_night -= pd.Timedelta(days=1)

number_of_nights = max(
    0,
    (last_completed_night - launch_date.normalize()).days + 1
)

# Calculate fixed cost for every enabled store-night,
# even if that store received zero orders.
total_fixed_cost = (
    number_of_stores
    * number_of_nights
    * night_store_cost
)

print("\n========== NIGHT FIXED COST ==========")
print("Night-enabled stores:", number_of_stores)
print("Calendar night periods:", number_of_nights)
print("Zero-order store-nights are included.")
print(f"Total night fixed cost: ₹{total_fixed_cost:,.2f}")

# =====================================================
# 13. FIXED COST ALLOCATION BY CITY
# =====================================================

stores_by_city = (
    night_enabled_stores.groupby("city")["store_id"]
    .nunique()
)

city_fixed_cost = (
    stores_by_city * number_of_nights * night_store_cost
)

print("\nFixed store cost by city:")
print(city_fixed_cost.to_string())

print(
    "\nCity fixed costs total:",
    f"₹{city_fixed_cost.sum():,.2f}"
)

if not np.isclose(city_fixed_cost.sum(), total_fixed_cost):
    raise ValueError(
        "City fixed cost allocation does not match total fixed cost."
    )

# =====================================================
# 14. APPLY FIXED COST TO NIGHT ORDERS
# For overall and hourly reporting, allocate the total
# fixed cost evenly across night orders.
# =====================================================

night_order_count = len(night_orders)

fixed_cost_per_order = (
    total_fixed_cost / night_order_count
    if night_order_count > 0 else 0
)

delivered["fixed_store_cost_per_order"] = np.where(
    delivered["is_night"],
    fixed_cost_per_order,
    0
)

delivered["contribution_margin"] = (
    delivered["cm_before_store_cost"]
    - delivered["fixed_store_cost_per_order"]
)

# =====================================================
# 15. COST CALCULATION DIAGNOSTICS
# =====================================================

print("\n========== COST CALCULATION CHECK ==========")

night_check = delivered[
    delivered["is_night"]
].copy()

print("Night delivered orders:", len(night_check))
print(f"Night GMV: ₹{night_check['gmv'].sum():,.2f}")
print(f"Night discounts: ₹{night_check['discount'].sum():,.2f}")
print(f"Night delivery fees: ₹{night_check['delivery_fee'].sum():,.2f}")
print(
    f"Night rider costs: ₹"
    f"{night_check[rider_cost_col].sum():,.2f}"
)
print(
    f"Night packaging costs: ₹"
    f"{len(night_check) * packaging_cost:,.2f}"
)
print(
    f"Night contribution before fixed cost: ₹"
    f"{night_check['cm_before_store_cost'].sum():,.2f}"
)
print(f"Night fixed store cost: ₹{total_fixed_cost:,.2f}")
print(
    f"Night contribution after fixed cost: ₹"
    f"{night_check['contribution_margin'].sum():,.2f}"
)

# =====================================================
# 16. CONTRIBUTION MARGIN BY HOUR
# =====================================================

print("\n========== CONTRIBUTION MARGIN BY HOUR ==========")

hourly_cm = (
    night_check.groupby("hour")
    .agg(
        orders=("order_id", "count"),
        cm_before_store_cost=("cm_before_store_cost", "sum"),
        contribution_margin=("contribution_margin", "sum")
    )
)

hourly_cm["cm_per_order"] = (
    hourly_cm["contribution_margin"]
    / hourly_cm["orders"]
)

print(hourly_cm.round(2).to_string())

# =====================================================
# 17. NIGHT CONTRIBUTION MARGIN BY CITY
# Allocate each city's own store fixed costs.
# =====================================================

print("\n========== NIGHT CM BY CITY ==========")

night_orders_cm = night_check.copy()

city_variable_cm = (
    night_orders_cm.groupby("city")["cm_before_store_cost"]
    .sum()
)

city_order_count = (
    night_orders_cm.groupby("city")["order_id"]
    .count()
)

night_city_results = pd.DataFrame({
    "variable_contribution": city_variable_cm,
    "orders": city_order_count
})

night_city_results["night_enabled_stores"] = (
    stores_by_city.reindex(
        night_city_results.index
    ).fillna(0)
)

night_city_results["fixed_store_cost"] = (
    night_city_results["night_enabled_stores"]
    * number_of_nights
    * night_store_cost
)

night_city_results["total_contribution_margin"] = (
    night_city_results["variable_contribution"]
    - night_city_results["fixed_store_cost"]
)

night_city_results["cm_per_order"] = (
    night_city_results["total_contribution_margin"]
    / night_city_results["orders"]
)

night_city_results = night_city_results.sort_values(
    "cm_per_order"
)

print(night_city_results.round(2).to_string())

# =====================================================
# 18. DAY VS NIGHT CONTRIBUTION MARGIN
# =====================================================

print("\n========== DAY VS NIGHT CONTRIBUTION ==========")

day_night_cm = delivered.groupby("is_night").agg(
    orders=("order_id", "count"),
    variable_contribution=("cm_before_store_cost", "sum"),
    total_contribution=("contribution_margin", "sum")
)

day_night_cm.index = day_night_cm.index.map({
    False: "Day",
    True: "Night"
})

day_night_cm["cm_per_order"] = (
    day_night_cm["total_contribution"]
    / day_night_cm["orders"]
)

print(day_night_cm.round(2).to_string())

# =====================================================
# 19. FINAL VALIDATION
# =====================================================

print("\n========== FINAL VALIDATION ==========")

print(
    "Night orders used in hourly analysis:",
    hourly_cm["orders"].sum()
)

print(
    "Night orders used in city analysis:",
    night_city_results["orders"].sum()
)

print(
    "Night fixed cost allocated:",
    f"₹{night_city_results['fixed_store_cost'].sum():,.2f}"
)

print(
    "Total fixed cost:",
    f"₹{total_fixed_cost:,.2f}"
)

if hourly_cm["orders"].sum() != night_order_count:
    raise ValueError("Hourly order count does not match night order count.")

if night_city_results["orders"].sum() != night_order_count:
    raise ValueError("City order count does not match night order count.")

if not np.isclose(
    night_city_results["fixed_store_cost"].sum(),
    total_fixed_cost
):
    raise ValueError("City fixed cost allocation validation failed.")

print("\n========== UNIT ECONOMICS COMPLETE ==========")
