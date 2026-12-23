import pandas as pd
from statsmodels.stats.weightstats import CompareMeans, DescrStatsW
from pathlib import Path

# Project folder
BASE_DIR = Path(__file__).resolve().parent.parent

RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

# Load required datasets
orders = pd.read_csv(PROCESSED_DIR / "cleaned_orders.csv")
experiment = pd.read_csv(RAW_DIR / "experiment_assignment.csv")
customers = pd.read_csv(RAW_DIR / "customers.csv")

print("\n========== DATASETS LOADED ==========")
print("Orders:", orders.shape)
print("Experiment:", experiment.shape)
print("Customers:", customers.shape)
# -----------------------------------------
# RANDOMISATION CHECK
# -----------------------------------------

print("\n========== RANDOMISATION CHECK ==========")

assignment_check = experiment.merge(
    customers,
    on="customer_id",
    how="left"
)

print("\nCustomer distribution by city and experiment group:")
print(pd.crosstab(
    assignment_check["city"],
    assignment_check["experiment_group"]
))

# -----------------------------------------
# CORRECT TIMESTAMP CONVERSION
# -----------------------------------------

orders["created_at_ist"] = pd.NaT

# App timestamps are already in IST
app_mask = orders["source_system"] == "app"

orders.loc[app_mask, "created_at_ist"] = pd.to_datetime(
    orders.loc[app_mask, "created_at"],
    errors="coerce"
)

# Legacy POS timestamps are in UTC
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

print("\n========== CORRECTED TIMESTAMPS ==========")
print("Valid timestamps:", orders["created_at_ist"].notna().sum())
print("Invalid timestamps:", orders["created_at_ist"].isna().sum())
# -----------------------------------------
# EXPERIMENT: NIGHT ORDER FREQUENCY
# -----------------------------------------

print("\n========== EXPERIMENT ANALYSIS ==========")

# Experiment launch date
launch_date = pd.Timestamp("2026-09-28")

# Keep only delivered night orders since launch
night_orders = orders[
    (orders["status"] == "DELIVERED") &
    (orders["created_at_ist"] >= launch_date) &
    (orders["created_at_ist"].dt.hour >= 0) &
    (orders["created_at_ist"].dt.hour < 4)
].copy()

# Attach experiment group to each order
experiment_orders = night_orders.merge(
    experiment[["customer_id", "experiment_group"]],
    on="customer_id",
    how="inner"
)

# Count night orders for each assigned customer
customer_orders = (
    experiment_orders.groupby("customer_id")
    .size()
    .reset_index(name="night_orders")
)

# Include customers who placed zero night orders
customer_results = experiment[
    ["customer_id", "experiment_group"]
].merge(
    customer_orders,
    on="customer_id",
    how="left"
)

customer_results["night_orders"] = (
    customer_results["night_orders"].fillna(0)
)

# Compare experiment groups
group_results = customer_results.groupby(
    "experiment_group"
).agg(
    assigned_users=("customer_id", "nunique"),
    total_night_orders=("night_orders", "sum"),
    average_night_orders_per_user=("night_orders", "mean")
).reset_index()

print("\nNight order frequency by experiment group:")
print(group_results.to_string(index=False))

# Calculate percentage lift
means = group_results.set_index("experiment_group")[
    "average_night_orders_per_user"
]

control_mean = means["control"]
treatment_mean = means["free_delivery"]

lift = ((treatment_mean - control_mean) / control_mean) * 100

print(f"\nControl average: {control_mean:.4f}")
print(f"Free delivery average: {treatment_mean:.4f}")
print(f"Percentage lift: {lift:.2f}%")
# -----------------------------------------
# STATISTICAL SIGNIFICANCE TEST
# -----------------------------------------

print("\n========== STATISTICAL SIGNIFICANCE ==========")

control_data = customer_results.loc[
    customer_results["experiment_group"] == "control",
    "night_orders"
]

treatment_data = customer_results.loc[
    customer_results["experiment_group"] == "free_delivery",
    "night_orders"
]

# Welch's independent two-sample t-test
from scipy.stats import ttest_ind

test_result = ttest_ind(
    treatment_data,
    control_data,
    equal_var=False
)

print("T-statistic:", round(test_result.statistic, 4))
print("P-value:", test_result.pvalue)

if test_result.pvalue < 0.05:
    print("Result: Statistically significant")
else:
    print("Result: Not statistically significant")

print("Significance level: 0.05")

# -----------------------------------------
# NIGHT ORDER CONVERSION RATE
# -----------------------------------------

print("\n========== NIGHT ORDER CONVERSION ==========")

customer_results["converted"] = (
    customer_results["night_orders"] > 0
)

conversion_results = customer_results.groupby(
    "experiment_group"
).agg(
    assigned_users=("customer_id", "nunique"),
    converted_users=("converted", "sum")
).reset_index()

conversion_results["conversion_rate"] = (
    conversion_results["converted_users"] /
    conversion_results["assigned_users"] * 100
)

print(conversion_results.to_string(index=False))

# -----------------------------------------
# CONVERSION RATE SIGNIFICANCE TEST
# -----------------------------------------

print("\n========== CONVERSION SIGNIFICANCE ==========")

from statsmodels.stats.proportion import proportions_ztest

converted = conversion_results.set_index(
    "experiment_group"
)["converted_users"]

assigned = conversion_results.set_index(
    "experiment_group"
)["assigned_users"]

successes = [
    int(converted["free_delivery"]),
    int(converted["control"])
]

sample_sizes = [
    int(assigned["free_delivery"]),
    int(assigned["control"])
]

z_stat, p_value = proportions_ztest(
    successes,
    sample_sizes
)

print("Z-statistic:", round(z_stat, 4))
print("P-value:", p_value)

if p_value < 0.05:
    print("Result: Conversion difference is statistically significant")
else:
    print("Result: Conversion difference is not statistically significant")
    # -----------------------------------------
# EXPERIMENT PERIOD CHECK
# -----------------------------------------

print("\n========== EXPERIMENT PERIOD ==========")

experiment_period = orders[
    orders["created_at_ist"] >= pd.Timestamp("2026-09-28")
].copy()

print("Experiment start:", experiment_period["created_at_ist"].min())
print("Experiment end:", experiment_period["created_at_ist"].max())

print("Orders since experiment launch:", len(experiment_period))

print(
    "Experiment days:",
    (experiment_period["created_at_ist"].max().date() -
     pd.Timestamp("2026-09-28").date()).days + 1
)
# -----------------------------------------
# EXPERIMENT PERIOD CHECK
# -----------------------------------------

# -----------------------------------------
# DELIVERY FEE COMPARISON
# -----------------------------------------

print("\n========== DELIVERY FEE COMPARISON ==========")

fee_comparison = experiment_orders.groupby(
    "experiment_group"
).agg(
    night_orders=("order_id", "count"),
    average_delivery_fee=("delivery_fee", "mean"),
    total_delivery_fee=("delivery_fee", "sum"),
    average_gmv=("gmv", "mean")
).reset_index()

print(fee_comparison.to_string(index=False))
# -----------------------------------------
# RIDER COST DATA CHECK
# -----------------------------------------

print("\n========== RIDER COST DATA ==========")

rider_cost = pd.read_csv(RAW_DIR / "cost_rider_by_hour.csv")

print("Columns:", rider_cost.columns.tolist())
print("\nRider cost data:")
print(rider_cost.to_string(index=False))
# -----------------------------------------
# EXPERIMENT VARIABLE CONTRIBUTION
# -----------------------------------------

print("\n========== VARIABLE CONTRIBUTION ==========")

# Map rider cost to each night order
experiment_orders["hour"] = (
    experiment_orders["created_at_ist"].dt.hour
)

experiment_orders = experiment_orders.merge(
    rider_cost,
    on="hour",
    how="left"
)

# Calculate net revenue
experiment_orders["net_revenue"] = (
    0.22 * (
        experiment_orders["gmv"] -
        experiment_orders["discount"]
    ) +
    experiment_orders["delivery_fee"]
)

# Calculate variable contribution per order
experiment_orders["variable_contribution"] = (
    experiment_orders["net_revenue"]
    - experiment_orders["rider_cost_per_order"]
    - 7
)

# Total contribution per customer
customer_margin = (
    experiment_orders.groupby("customer_id")
    ["variable_contribution"]
    .sum()
    .reset_index()
)

# Include customers with zero night orders
customer_margin = experiment[
    ["customer_id", "experiment_group"]
].merge(
    customer_margin,
    on="customer_id",
    how="left"
)

customer_margin["variable_contribution"] = (
    customer_margin["variable_contribution"].fillna(0)
)

# Compare both groups
margin_results = customer_margin.groupby(
    "experiment_group"
).agg(
    assigned_users=("customer_id", "nunique"),
    total_variable_contribution=("variable_contribution", "sum"),
    contribution_per_user=("variable_contribution", "mean")
).reset_index()

print(margin_results.to_string(index=False))
# -----------------------------------------
# CONTRIBUTION SIGNIFICANCE TEST
# -----------------------------------------

print("\n========== CONTRIBUTION SIGNIFICANCE ==========")

from scipy.stats import ttest_ind

control_margin = customer_margin.loc[
    customer_margin["experiment_group"] == "control",
    "variable_contribution"
]

treatment_margin = customer_margin.loc[
    customer_margin["experiment_group"] == "free_delivery",
    "variable_contribution"
]

margin_test = ttest_ind(
    treatment_margin,
    control_margin,
    equal_var=False
)

print("T-statistic:", round(margin_test.statistic, 4))
print("P-value:", margin_test.pvalue)

if margin_test.pvalue < 0.05:
    print("Result: Contribution difference is statistically significant")
else:
    print("Result: Contribution difference is not statistically significant")
    # -----------------------------------------
# AOV COMPARISON WITH 95% CONFIDENCE INTERVALS
# -----------------------------------------

print("\n========== AOV COMPARISON ==========")

from scipy.stats import t, sem

aov_results = experiment_orders.groupby(
    "experiment_group"
)["gmv"].agg(["count", "mean", "std"])

for group in ["control", "free_delivery"]:
    values = experiment_orders.loc[
        experiment_orders["experiment_group"] == group,
        "gmv"
    ]

    mean_aov = values.mean()
    standard_error = sem(values)
    margin_error = t.ppf(0.975, len(values) - 1) * standard_error

    print(f"\n{group}")
    print("Orders:", len(values))
    print("Average order value: ₹", round(mean_aov, 2))
    print(
        "95% Confidence Interval: ₹",
        round(mean_aov - margin_error, 2),
        "to ₹",
        round(mean_aov + margin_error, 2)
    )

# -----------------------------------------
# WEEK-BY-WEEK EXPERIMENT ANALYSIS
# -----------------------------------------

print("\n========== WEEK-BY-WEEK NOVELTY ANALYSIS ==========")

experiment_orders["week_start"] = (
    experiment_orders["created_at_ist"]
    .dt.to_period("W")
    .apply(lambda period: period.start_time)
)

weekly_orders = experiment_orders.groupby(
    ["week_start", "experiment_group"]
).agg(
    night_orders=("order_id", "count"),
    unique_customers=("customer_id", "nunique")
).reset_index()

assigned_users = experiment.groupby(
    "experiment_group"
)["customer_id"].nunique()

weekly_orders["assigned_users"] = (
    weekly_orders["experiment_group"].map(assigned_users)
)

weekly_orders["orders_per_assigned_user"] = (
    weekly_orders["night_orders"]
    / weekly_orders["assigned_users"]
)

weekly_comparison = weekly_orders.pivot(
    index="week_start",
    columns="experiment_group",
    values="orders_per_assigned_user"
)

weekly_comparison["lift_percent"] = (
    (
        weekly_comparison["free_delivery"]
        / weekly_comparison["control"]
    ) - 1
) * 100

print(weekly_comparison.round(4).to_string())

print("\nInterpretation:")
print(
    "Compare weekly lift to see whether the free-delivery effect "
    "remains consistent or weakens over time."
)