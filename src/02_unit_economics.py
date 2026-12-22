
import pandas as pd
import json
from pathlib import Path

# Find the main project folder
BASE_DIR = Path(__file__).resolve().parent.parent

# Define data folder paths
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

# Load datasets
orders = pd.read_csv(PROCESSED_DIR / "cleaned_orders.csv")
experiment = pd.read_csv(RAW_DIR / "experiment_assignment.csv")
stores = pd.read_csv(RAW_DIR / "stores.csv")
rider_cost = pd.read_csv(RAW_DIR / "cost_rider_by_hour.csv")

# Load cost assumptions
with open(RAW_DIR / "cost_sheet.json", "r") as file:
    costs = json.load(file)

# Display dataset information
print("UNIT ECONOMICS ANALYSIS")
print("-----------------------")

print("\nCleaned Orders:", orders.shape)
print("Experiment Data:", experiment.shape)
print("Stores Data:", stores.shape)
print("Rider Cost Data:", rider_cost.shape)

print("\nOrder Columns:")
print(orders.columns.tolist())

print("\nTimestamp Sources:")
print(orders["source_system"].value_counts())

print("\nCost Assumptions:")
print(costs)

# STEP 2: Convert timestamps to IST

# Create an empty IST timestamp column
orders["created_at_ist"] = pd.Series(
    index=orders.index,
    dtype="datetime64[ns, Asia/Kolkata]"
)

# App timestamps are already in IST
app_mask = orders["source_system"] == "app"

app_time = pd.to_datetime(
    orders.loc[app_mask, "created_at"],
    format="mixed",
    errors="coerce"
)

orders.loc[app_mask, "created_at_ist"] = (
    app_time.dt.tz_localize("Asia/Kolkata")
)

# Legacy POS timestamps are in UTC
legacy_mask = orders["source_system"] == "legacy_pos"

legacy_time = pd.to_datetime(
    orders.loc[legacy_mask, "created_at"],
    format="mixed",
    utc=True,
    errors="coerce"
)

orders.loc[legacy_mask, "created_at_ist"] = (
    legacy_time.dt.tz_convert("Asia/Kolkata")
)

# Extract date and hour in IST
orders["order_date_ist"] = orders["created_at_ist"].dt.date
orders["order_hour_ist"] = orders["created_at_ist"].dt.hour

# Identify night orders: 00:00 to 03:59 IST
orders["is_night"] = orders["order_hour_ist"] < 4

# Identify orders placed since launch
launch_date = pd.Timestamp("2026-09-28").date()

orders["since_launch"] = (
    orders["order_date_ist"] >= launch_date
)

# Display validation results
print("\nTIMESTAMP CONVERSION RESULTS")
print("----------------------------")

print("Invalid timestamps:", orders["created_at_ist"].isna().sum())

print("\nSample converted timestamps:")
print(
    orders[["source_system", "created_at", "created_at_ist"]]
    .head(10)
    .to_string(index=False)
)

print("\nNight vs Day:")
print(orders["is_night"].value_counts())

print("\nOrders since launch:", orders["since_launch"].sum())

print("\nStatus counts:")
print(orders["status"].value_counts())

print("\nTest order counts:")
print(orders["is_test"].value_counts())

# STEP 3: Separate delivered orders and refunds

# Exclude test orders from business analysis
business_orders = orders[orders["is_test"] == False].copy()

# Keep delivered orders for order-based questions
delivered_orders = business_orders[
    business_orders["status"] == "DELIVERED"
].copy()

# Keep refunds separately
refund_orders = business_orders[
    business_orders["status"] == "REFUNDED"
].copy()

# Filter delivered orders since launch
delivered_since_launch = delivered_orders[
    delivered_orders["since_launch"] == True
].copy()

# Filter refunds since launch
refunds_since_launch = refund_orders[
    refund_orders["since_launch"] == True
].copy()

print("\nBUSINESS DATA PREPARATION")
print("-------------------------")

print("Business orders:", len(business_orders))
print("Delivered orders:", len(delivered_orders))
print("Refund records:", len(refund_orders))
print("Delivered orders since launch:", len(delivered_since_launch))
print("Refund records since launch:", len(refunds_since_launch))

print("\nDelivered night orders since launch:",
      delivered_since_launch["is_night"].sum())

print("Delivered day orders since launch:",
      (~delivered_since_launch["is_night"]).sum())

# STEP 4: Verify refund order links

refund_orders["original_order_id"] = (
    refund_orders["order_id"].str.replace(r"-R$", "", regex=True)
)

# Check whether original order IDs exist
original_ids = set(delivered_orders["order_id"])

refund_orders["original_order_exists"] = (
    refund_orders["original_order_id"].isin(original_ids)
)

print("\nREFUND LINK VALIDATION")
print("----------------------")

print("Total refund records:", len(refund_orders))

print(
    "Refunds linked to delivered orders:",
    refund_orders["original_order_exists"].sum()
)

print(
    "Refunds without matching delivered orders:",
    (~refund_orders["original_order_exists"]).sum()
)

print("\nSample refund records:")
print(
    refund_orders[
        ["order_id", "original_order_id", "gmv",
         "original_order_exists"]
    ].head(10).to_string(index=False)
)

# STEP 5: Calculate Net GMV and Refund Rates

# Get original order details
original_order_info = delivered_orders[
    ["order_id", "city", "is_night", "since_launch"]
].rename(columns={
    "order_id": "original_order_id",
    "city": "original_city",
    "is_night": "original_is_night",
    "since_launch": "original_since_launch"
})

# Connect refunds to original delivered orders
refunds_linked = refund_orders.merge(
    original_order_info,
    on="original_order_id",
    how="left"
)

# Keep refunds whose original orders were placed since launch
refunds_since_launch = refunds_linked[
    refunds_linked["original_since_launch"] == True
].copy()

# Q2: Net GMV by city since launch
city_gmv = delivered_since_launch.groupby("city")["gmv"].sum()

city_refunds = refunds_since_launch.groupby("original_city")["gmv"].sum()
city_refunds.index.name = "city"

net_gmv_by_city = (
    city_gmv.add(city_refunds, fill_value=0)
    .sort_values(ascending=False)
)

print("\nQUESTION 2: NET GMV BY CITY")
print("---------------------------")
print(net_gmv_by_city.round(2))

# Q9: Refund rate for night and day orders
delivered_gmv_by_period = (
    delivered_since_launch.groupby("is_night")["gmv"].sum()
)

refunded_gmv_by_period = (
    refunds_since_launch.groupby("original_is_night")["gmv"].sum()
)

refunded_gmv_by_period.index.name = "is_night"

refund_rate = (
    -refunded_gmv_by_period
    / delivered_gmv_by_period
    * 100
)

print("\nQUESTION 9: REFUND RATE")
print("-----------------------")
print("Day refund rate: {:.2f}%".format(refund_rate.get(False, 0)))
print("Night refund rate: {:.2f}%".format(refund_rate.get(True, 0)))

# STEP 6: Night Order Share, Average Order Value and On-Time Delivery

# Q3: Percentage of night orders since launch

total_orders = len(delivered_since_launch)
total_night_orders = delivered_since_launch["is_night"].sum()

night_order_share = (total_night_orders / total_orders) * 100

print("\nQUESTION 3: NIGHT ORDER SHARE")
print("-----------------------------")
print("Total delivered orders:", total_orders)
print("Night delivered orders:", total_night_orders)
print("Night order share: {:.2f}%".format(night_order_share))


# Q4: Average Order Value (GMV) - Night vs Day

average_order_value = (
    delivered_since_launch.groupby("is_night")["gmv"].mean()
)

print("\nQUESTION 4: AVERAGE ORDER VALUE")
print("--------------------------------")
print("Day AOV: Rs. {:.2f}".format(average_order_value.get(False, 0)))
print("Night AOV: Rs. {:.2f}".format(average_order_value.get(True, 0)))


# Q5: On-Time Delivery Percentage - Night vs Day

delivered_since_launch["is_on_time"] = (
    delivered_since_launch["delivered_minutes"]
    <= delivered_since_launch["promised_minutes"]
)

on_time_percentage = (
    delivered_since_launch.groupby("is_night")["is_on_time"].mean() * 100
)

print("\nQUESTION 5: ON-TIME DELIVERY")
print("----------------------------")
print("Day on-time: {:.2f}%".format(on_time_percentage.get(False, 0)))
print("Night on-time: {:.2f}%".format(on_time_percentage.get(True, 0)))

# STEP 6: Contribution Margin Analysis

# Get refund GMV for each original order
refund_gmv_by_order = (
    refunds_since_launch.groupby("original_order_id")["gmv"].sum()
)

# Work on a copy of delivered orders since launch
cm_orders = delivered_since_launch.copy()

# Attach refund amounts to original orders
cm_orders["refund_gmv"] = (
    cm_orders["order_id"]
    .map(refund_gmv_by_order)
    .fillna(0)
)

# Calculate net revenue after discounts and refunds
gross_margin = costs["gross_margin_on_goods"]
packaging_cost = costs["packaging_cost_per_order"]

cm_orders["net_revenue"] = (
    gross_margin
    * (cm_orders["gmv"] - cm_orders["discount"] + cm_orders["refund_gmv"])
    + cm_orders["delivery_fee"]
)

# Attach rider cost using the order hour
rider_cost_map = rider_cost.set_index("hour")["rider_cost_per_order"]

cm_orders["rider_cost"] = (
    cm_orders["order_hour_ist"].map(rider_cost_map)
)

# Calculate contribution before fixed night-store costs
cm_orders["cm_before_store_cost"] = (
    cm_orders["net_revenue"]
    - cm_orders["rider_cost"]
    - packaging_cost
)

# Count calendar nights from launch through the last order date
last_order_date = max(delivered_since_launch["order_date_ist"])

number_of_nights = len(
    pd.date_range(start=launch_date, end=last_order_date, freq="D")
)

# Calculate fixed night-store cost, including zero-order store-nights
night_store_cost = costs[
    "night_store_cost_per_store_per_night_inr"
]

night_enabled_stores = stores[
    stores["night_enabled"] == True
]

total_night_store_cost = (
    len(night_enabled_stores)
    * number_of_nights
    * night_store_cost
)

# Q6: Contribution margin per order for day and night
day_orders_cm = cm_orders[cm_orders["is_night"] == False]
night_orders_cm = cm_orders[cm_orders["is_night"] == True]

day_cm_per_order = (
    day_orders_cm["cm_before_store_cost"].sum()
    / len(day_orders_cm)
)

night_cm_per_order = (
    night_orders_cm["cm_before_store_cost"].sum()
    - total_night_store_cost
) / len(night_orders_cm)

print("\nQUESTION 6: CONTRIBUTION MARGIN PER ORDER")
print("-----------------------------------------")
print("Number of calendar nights:", number_of_nights)
print("Night-enabled stores:", len(night_enabled_stores))
print("Total night-store fixed cost: Rs. {:.2f}".format(
    total_night_store_cost
))
print("Day contribution margin per order: Rs. {:.2f}".format(
    day_cm_per_order
))
print("Night contribution margin per order: Rs. {:.2f}".format(
    night_cm_per_order
))

# Q7: City with the most negative night contribution margin per order

night_city_cm = (
    night_orders_cm.groupby("city")["cm_before_store_cost"].sum()
)

night_city_order_count = (
    night_orders_cm.groupby("city")["order_id"].count()
)

night_stores_by_city = (
    night_enabled_stores.groupby("city")["store_id"].count()
)

night_fixed_cost_by_city = (
    night_stores_by_city
    * number_of_nights
    * night_store_cost
)

city_night_cm_per_order = (
    night_city_cm - night_fixed_cost_by_city
) / night_city_order_count

city_night_cm_per_order = city_night_cm_per_order.sort_values()

print("\nQUESTION 7: NIGHT CONTRIBUTION MARGIN BY CITY")
print("---------------------------------------------")
print(city_night_cm_per_order.round(2))

print("\nCity with the most negative night contribution margin:")
print(city_night_cm_per_order.idxmin())

# STEP 7: Night Repeat Rate

# Select night orders since launch
night_orders = delivered_since_launch[
    delivered_since_launch["is_night"] == True
].copy()

# Count night orders placed by each customer
night_orders_per_customer = (
    night_orders.groupby("customer_id")["order_id"].count()
)

# Customers who placed at least one night order
total_night_customers = len(night_orders_per_customer)

# Customers who placed two or more night orders
repeat_night_customers = (
    night_orders_per_customer >= 2
).sum()

# Calculate night repeat rate
night_repeat_rate = (
    repeat_night_customers / total_night_customers
) * 100

print("\nQUESTION 8: NIGHT REPEAT RATE")
print("-----------------------------")
print("Customers with at least one night order:", total_night_customers)
print("Customers with 2 or more night orders:", repeat_night_customers)
print("Night repeat rate: {:.2f}%".format(night_repeat_rate))

# STEP 8: Duplicate Order Rows Removed

raw_orders = pd.read_csv(RAW_DIR / "orders.csv")

raw_row_count = len(raw_orders)
cleaned_row_count = len(orders)

duplicate_rows_removed = raw_row_count - cleaned_row_count

print("\nQUESTION 10: DUPLICATE ORDER ROWS REMOVED")
print("----------------------------------------")
print("Raw order rows:", raw_row_count)
print("Cleaned order rows:", cleaned_row_count)
print("Duplicate rows removed:", duplicate_rows_removed)

# STEP 9: Count Raw UTC Timestamp Rows

utc_rows = raw_orders[
    raw_orders["source_system"] == "legacy_pos"
]

utc_count = len(utc_rows)

print("\nQUESTION 11: RAW UTC TIMESTAMP ROWS")
print("----------------------------------")
print("Total raw UTC timestamp rows:", utc_count)
# STEP 10: EXPERIMENT ANALYSIS (QUESTION 12)

# Select night orders placed since launch
night_experiment_orders = delivered_since_launch[
    delivered_since_launch["is_night"] == True
].copy()

# Convert assignment date into date format
experiment["assigned_at"] = pd.to_datetime(
    experiment["assigned_at"]
).dt.date

# Connect night orders with experiment groups
night_experiment_orders = night_experiment_orders.merge(
    experiment[["customer_id", "experiment_group", "assigned_at"]],
    on="customer_id",
    how="inner"
)

# Keep orders placed on or after the customer's assignment date
night_experiment_orders = night_experiment_orders[
    night_experiment_orders["order_date_ist"]
    >= night_experiment_orders["assigned_at"]
]

# Count night orders for each customer
customer_night_counts = (
    night_experiment_orders.groupby("customer_id")["order_id"].count()
)

# Include all assigned customers, even those with zero night orders
experiment_results = experiment[
    ["customer_id", "experiment_group"]
].copy()

experiment_results["night_orders"] = (
    experiment_results["customer_id"]
    .map(customer_night_counts)
    .fillna(0)
)

# Calculate average night orders per assigned customer
group_results = experiment_results.groupby("experiment_group")[
    "night_orders"
].agg(["sum", "count", "mean"])

print("\nQUESTION 12: FREE DELIVERY EXPERIMENT")
print("-------------------------------------")
print(group_results)

# Calculate percentage lift
control_avg = group_results.loc["control", "mean"]
free_delivery_avg = group_results.loc["free_delivery", "mean"]

lift = ((free_delivery_avg / control_avg) - 1) * 100

print(f"\nControl average: {control_avg:.4f}")
print(f"Free delivery average: {free_delivery_avg:.4f}")
print(f"Percentage lift: {lift:.2f}%")