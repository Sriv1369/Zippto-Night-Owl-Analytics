
import pandas as pd
import numpy as np
from pathlib import Path
from scipy import stats

# -----------------------------------------
# FILE PATHS
# -----------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

# -----------------------------------------
# LOAD DATA
# -----------------------------------------

orders = pd.read_csv(PROCESSED_DIR / "cleaned_orders.csv")
experiment = pd.read_csv(RAW_DIR / "experiment_assignment.csv")
customers = pd.read_csv(RAW_DIR / "customers.csv")
rider_cost = pd.read_csv(RAW_DIR / "cost_rider_by_hour.csv")

cost_sheet = pd.read_json(
    RAW_DIR / "cost_sheet.json",
    typ="series"
)

print("\n========== EXPERIMENT ANALYSIS ==========")

# -----------------------------------------
# TIMESTAMP CONVERSION TO IST
# -----------------------------------------

orders["created_at_ist"] = pd.NaT

app_mask = orders["source_system"] == "app"

orders.loc[app_mask, "created_at_ist"] = pd.to_datetime(
    orders.loc[app_mask, "created_at"],
    errors="coerce"
)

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

orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"]
)

experiment["assigned_at"] = pd.to_datetime(
    experiment["assigned_at"]
)

# -----------------------------------------
# EXPERIMENT PERIOD
# -----------------------------------------

experiment_start = pd.Timestamp("2026-09-28 00:00:00")

# -----------------------------------------
# RANDOMIZATION CHECK
# -----------------------------------------

print("\n1. RANDOMIZATION CHECK")
print("----------------------")

print("\nExperiment group sizes:")
print(experiment["experiment_group"].value_counts())

assignment_check = experiment.merge(
    customers[["customer_id", "city"]],
    on="customer_id",
    how="left"
)

city_table = pd.crosstab(
    assignment_check["city"],
    assignment_check["experiment_group"]
)

print("\nCustomer distribution by city and group:")
print(city_table)

chi2, city_p_value, dof, expected = stats.chi2_contingency(
    city_table
)

print(f"\nCity balance p-value: {city_p_value:.6f}")

# -----------------------------------------
# PREPARE EXPERIMENT ORDERS
# -----------------------------------------

experiment_orders = orders.merge(
    experiment[
        ["customer_id", "experiment_group", "assigned_at"]
    ],
    on="customer_id",
    how="inner"
)

experiment_orders = experiment_orders[
    (experiment_orders["created_at_ist"] >= experiment_orders["assigned_at"])
    & (experiment_orders["created_at_ist"] >= experiment_start)
    & (experiment_orders["created_at_ist"].dt.hour.between(0, 3))
    & (experiment_orders["status"] == "DELIVERED")
].copy()

experiment_orders["order_week"] = (
    experiment_orders["created_at_ist"]
    .dt.to_period("W")
    .astype(str)
)

print("\nDelivered night experiment orders:")
print(len(experiment_orders))

# -----------------------------------------
# CUSTOMER-LEVEL METRICS
# -----------------------------------------

customer_metrics = experiment[
    ["customer_id", "experiment_group"]
].copy()

customer_order_metrics = experiment_orders.groupby(
    "customer_id"
).agg(
    night_orders=("order_id", "count"),
    night_gmv=("gmv", "sum"),
    night_discount=("discount", "sum"),
    night_delivery_fee=("delivery_fee", "sum")
).reset_index()

customer_metrics = customer_metrics.merge(
    customer_order_metrics,
    on="customer_id",
    how="left"
)

metric_columns = [
    "night_orders",
    "night_gmv",
    "night_discount",
    "night_delivery_fee"
]

customer_metrics[metric_columns] = (
    customer_metrics[metric_columns].fillna(0)
)

customer_metrics["converted"] = (
    customer_metrics["night_orders"] > 0
).astype(int)

# -----------------------------------------
# CONVERSION RATE
# -----------------------------------------

print("\n2. CONVERSION RATE")
print("------------------")

conversion = customer_metrics.groupby(
    "experiment_group"
).agg(
    converted_customers=("converted", "sum"),
    assigned_customers=("customer_id", "count"),
    conversion_rate=("converted", "mean")
)

print(conversion)

control = customer_metrics.loc[
    customer_metrics["experiment_group"] == "control",
    "converted"
]

treatment = customer_metrics.loc[
    customer_metrics["experiment_group"] == "free_delivery",
    "converted"
]

p1 = control.mean()
p2 = treatment.mean()

n1 = len(control)
n2 = len(treatment)

absolute_lift = p2 - p1

relative_lift = (
    absolute_lift / p1 * 100
    if p1 != 0 else np.nan
)

standard_error = np.sqrt(
    p1 * (1 - p1) / n1
    + p2 * (1 - p2) / n2
)

ci_low = absolute_lift - 1.96 * standard_error
ci_high = absolute_lift + 1.96 * standard_error

pooled_rate = (
    control.sum() + treatment.sum()
) / (n1 + n2)

pooled_se = np.sqrt(
    pooled_rate * (1 - pooled_rate)
    * (1 / n1 + 1 / n2)
)

z_score = absolute_lift / pooled_se

conversion_p = 2 * (
    1 - stats.norm.cdf(abs(z_score))
)

print(f"\nAbsolute conversion lift: {absolute_lift * 100:.2f} percentage points")
print(f"Relative conversion lift: {relative_lift:.2f}%")
print(
    f"95% confidence interval: "
    f"{ci_low * 100:.2f} to {ci_high * 100:.2f} percentage points"
)
print(f"Conversion p-value: {conversion_p:.6f}")

# -----------------------------------------
# ORDER FREQUENCY
# -----------------------------------------

print("\n3. NIGHT ORDER FREQUENCY")
print("------------------------")

frequency = customer_metrics.groupby(
    "experiment_group"
).agg(
    total_night_orders=("night_orders", "sum"),
    assigned_customers=("customer_id", "count"),
    average_orders_per_customer=("night_orders", "mean")
)

print(frequency)

control_frequency = customer_metrics.loc[
    customer_metrics["experiment_group"] == "control",
    "night_orders"
]

treatment_frequency = customer_metrics.loc[
    customer_metrics["experiment_group"] == "free_delivery",
    "night_orders"
]

frequency_test = stats.ttest_ind(
    treatment_frequency,
    control_frequency,
    equal_var=False
)

print(
    "Difference in orders per assigned customer: "
    f"{treatment_frequency.mean() - control_frequency.mean():.4f}"
)

print(f"Frequency p-value: {frequency_test.pvalue:.6f}")

# -----------------------------------------
# AVERAGE ORDER VALUE
# -----------------------------------------

print("\n4. AVERAGE ORDER VALUE")
print("----------------------")

aov = experiment_orders.groupby(
    "experiment_group"
)["gmv"].mean()

print(aov)

control_aov = experiment_orders.loc[
    experiment_orders["experiment_group"] == "control",
    "gmv"
]

treatment_aov = experiment_orders.loc[
    experiment_orders["experiment_group"] == "free_delivery",
    "gmv"
]

aov_test = stats.ttest_ind(
    treatment_aov,
    control_aov,
    equal_var=False
)

print(
    f"AOV difference: ₹"
    f"{treatment_aov.mean() - control_aov.mean():.2f}"
)

print(f"AOV p-value: {aov_test.pvalue:.6f}")

# -----------------------------------------
# CONTRIBUTION MARGIN
# -----------------------------------------

print("\n5. CONTRIBUTION MARGIN")
print("----------------------")

hour_col = next(
    (
        column for column in rider_cost.columns
        if "hour" in column.lower()
    ),
    rider_cost.columns[0]
)

cost_columns = [
    column for column in rider_cost.columns
    if column != hour_col
    and pd.api.types.is_numeric_dtype(rider_cost[column])
]

if not cost_columns:
    raise ValueError(
        "Rider cost column not found in cost_rider_by_hour.csv"
    )

rider_cost_col = cost_columns[0]

rider_cost["hour_key"] = pd.to_numeric(
    rider_cost[hour_col],
    errors="coerce"
)

experiment_orders["hour_key"] = (
    experiment_orders["created_at_ist"].dt.hour
)

experiment_orders = experiment_orders.merge(
    rider_cost[["hour_key", rider_cost_col]],
    on="hour_key",
    how="left"
)

if experiment_orders[rider_cost_col].isna().any():
    raise ValueError(
        "Some experiment orders have missing rider costs."
    )

gross_margin = float(
    cost_sheet["gross_margin_on_goods"]
)

packaging_cost = float(
    cost_sheet["packaging_cost_per_order"]
)

night_store_cost = float(
    cost_sheet["night_store_cost_per_store_per_night_inr"]
)

all_night_orders = orders[
    (orders["status"] == "DELIVERED")
    & (orders["created_at_ist"] >= experiment_start)
    & (orders["created_at_ist"].dt.hour.between(0, 3))
].copy()

number_of_nights = (
    all_night_orders["created_at_ist"].dt.date.nunique()
)

night_enabled_stores = 16

total_fixed_cost = (
    night_store_cost
    * night_enabled_stores
    * number_of_nights
)

fixed_cost_per_order = (
    total_fixed_cost / len(all_night_orders)
    if len(all_night_orders) > 0 else 0
)

experiment_orders["contribution_margin"] = (
    gross_margin
    * (
        experiment_orders["gmv"]
        - experiment_orders["discount"]
    )
    + experiment_orders["delivery_fee"]
    - experiment_orders[rider_cost_col]
    - packaging_cost
    - fixed_cost_per_order
)

print("\nAverage contribution margin per order:")
print(
    experiment_orders.groupby(
        "experiment_group"
    )["contribution_margin"].mean()
)

customer_margin = experiment_orders.groupby(
    "customer_id"
)["contribution_margin"].sum()

customer_metrics["contribution_margin"] = (
    customer_metrics["customer_id"]
    .map(customer_margin)
    .fillna(0)
)

print("\nContribution margin per assigned customer:")
print(
    customer_metrics.groupby(
        "experiment_group"
    )["contribution_margin"].mean()
)

control_margin = customer_metrics.loc[
    customer_metrics["experiment_group"] == "control",
    "contribution_margin"
]

treatment_margin = customer_metrics.loc[
    customer_metrics["experiment_group"] == "free_delivery",
    "contribution_margin"
]

margin_test = stats.ttest_ind(
    treatment_margin,
    control_margin,
    equal_var=False
)

margin_difference = (
    treatment_margin.mean() - control_margin.mean()
)

print(
    f"\nMargin difference per assigned customer: "
    f"₹{margin_difference:.2f}"
)

print(f"Margin p-value: {margin_test.pvalue:.6f}")

# -----------------------------------------
# WEEKLY NOVELTY EFFECT
# -----------------------------------------

print("\n6. WEEKLY NOVELTY EFFECT")
print("------------------------")

weekly_orders = experiment_orders.groupby(
    ["order_week", "experiment_group"]
).agg(
    night_orders=("order_id", "count"),
    total_gmv=("gmv", "sum"),
    average_order_value=("gmv", "mean"),
    average_margin=("contribution_margin", "mean")
).reset_index()

weekly_customers = experiment_orders.groupby(
    ["order_week", "experiment_group"]
).agg(
    active_customers=("customer_id", "nunique"),
    total_orders=("order_id", "count")
).reset_index()

weekly_customers["orders_per_active_customer"] = (
    weekly_customers["total_orders"]
    / weekly_customers["active_customers"]
)

print("\nWeekly experiment performance:")
print(weekly_orders.to_string(index=False))

print("\nWeekly active customer frequency:")
print(weekly_customers.to_string(index=False))

# -----------------------------------------
# FINAL SUMMARY
# -----------------------------------------

print("\n7. EXPERIMENT SUMMARY")
print("--------------------")

print(f"Control conversion: {p1 * 100:.2f}%")
print(f"Free delivery conversion: {p2 * 100:.2f}%")
print(f"Relative conversion lift: {relative_lift:.2f}%")

print(f"Conversion p-value: {conversion_p:.6f}")

if conversion_p < 0.05:
    print("Conversion difference is statistically significant.")
else:
    print("Conversion difference is not statistically significant.")

print(
    "\nInterpretation: Compare conversion, order frequency, "
    "AOV and contribution margin together before recommending "
    "free delivery. A higher order rate alone does not prove "
    "that the promotion is profitable."
)

print("\n========== EXPERIMENT ANALYSIS COMPLETE ==========")
