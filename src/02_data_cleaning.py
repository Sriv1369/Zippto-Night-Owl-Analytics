
import pandas as pd
from pathlib import Path

# =====================================================
# 1. DEFINE PROJECT PATHS
# =====================================================

BASE_DIR = Path(__file__).resolve().parent.parent

input_file = BASE_DIR / "data" / "raw" / "orders.csv"
output_file = BASE_DIR / "data" / "processed" / "cleaned_orders.csv"

# =====================================================
# 2. LOAD RAW DATASET
# =====================================================

orders = pd.read_csv(input_file)

original_rows = len(orders)

print("\n========== DATA CLEANING STARTED ==========")
print("Original dataset rows:", original_rows)


# =====================================================
# 3. REMOVE EXACT DUPLICATE ROWS
# =====================================================

before_exact_dedup = len(orders)

orders = orders.drop_duplicates().copy()

exact_duplicates_removed = before_exact_dedup - len(orders)

print("\n========== EXACT DUPLICATES ==========")
print("Exact duplicate rows removed:", exact_duplicates_removed)
print("Rows after exact duplicate removal:", len(orders))


# =====================================================
# 4. REMOVE DUPLICATE ORDER IDs
# Give priority to app records
# =====================================================

# Assign priority to each source system
orders["source_priority"] = (
    orders["source_system"]
    .astype(str)
    .str.strip()
    .str.lower()
    .map({
        "app": 1,
        "legacy_pos": 2
    })
    .fillna(99)
)

before_order_dedup = len(orders)

# Sort so app records are selected first
orders = orders.sort_values(
    by=["order_id", "source_priority"],
    kind="mergesort"
)

# Keep only one record per order ID
orders = orders.drop_duplicates(
    subset="order_id",
    keep="first"
).copy()

duplicate_order_ids_removed = before_order_dedup - len(orders)

# Remove helper column
orders = orders.drop(columns=["source_priority"])

print("\n========== DUPLICATE ORDER IDs ==========")
print("Duplicate order ID rows removed:", duplicate_order_ids_removed)
print("Rows after order ID deduplication:", len(orders))


# =====================================================
# 5. REMOVE TEST ORDERS
# =====================================================

test_mask = (
    orders["is_test"]
    .astype(str)
    .str.strip()
    .str.lower()
    .isin(["true", "1", "yes", "y"])
)

test_orders_removed = int(test_mask.sum())

orders = orders.loc[~test_mask].copy()

print("\n========== TEST ORDER REMOVAL ==========")
print("Test orders removed:", test_orders_removed)
print("Rows after removing test orders:", len(orders))


# =====================================================
# 6. STANDARDIZE CITY NAMES
# =====================================================

city_mapping = {
    "mumbai": "Mumbai",
    "bombay": "Mumbai",

    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",

    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",

    "hyd": "Hyderabad",
    "hyderabad": "Hyderabad"
}

orders["city"] = (
    orders["city"]
    .astype("string")
    .str.strip()
    .str.lower()
    .map(city_mapping)
    .fillna(orders["city"].astype("string").str.strip().str.title())
)

print("\n========== CITY STANDARDIZATION ==========")
print("City distribution:")
print(orders["city"].value_counts(dropna=False))


# =====================================================
# 7. CHECK TIMESTAMP SOURCE COUNTS
# Timestamp conversion is handled in the analysis scripts.
# =====================================================

print("\n========== TIMESTAMP CHECK ==========")

if "source_system" in orders.columns:
    print("Rows by source system:")
    print(orders["source_system"].value_counts(dropna=False))

if "created_at" in orders.columns:
    print("Missing timestamps:", orders["created_at"].isna().sum())


# =====================================================
# 8. CHECK REFUND RECORDS
# Keep refund rows because their negative GMV must
# be included when calculating net GMV.
# =====================================================

print("\n========== REFUND CHECK ==========")

if "status" in orders.columns:
    refund_mask = (
        orders["status"]
        .astype(str)
        .str.strip()
        .str.upper()
        .eq("REFUNDED")
    )

    print("Refund records retained:", int(refund_mask.sum()))

    if "gmv" in orders.columns:
        print(
            "Refund records with negative GMV:",
            int((refund_mask & (orders["gmv"] < 0)).sum())
        )


# =====================================================
# 9. SAVE CLEANED DATASET
# =====================================================

output_file.parent.mkdir(parents=True, exist_ok=True)

orders.to_csv(output_file, index=False)

print("\nCleaned dataset saved successfully!")
print("Output file:", output_file)


# =====================================================
# 10. FINAL VALIDATION
# =====================================================

cleaned = pd.read_csv(output_file)

print("\n========== FINAL VALIDATION ==========")

print("Original rows:", original_rows)
print("Exact duplicate rows removed:", exact_duplicates_removed)
print("Duplicate order ID rows removed:", duplicate_order_ids_removed)
print("Test orders removed:", test_orders_removed)

print("\nFinal cleaned rows:", len(cleaned))
print("Unique order IDs:", cleaned["order_id"].nunique())
print(
    "Remaining duplicate order IDs:",
    cleaned["order_id"].duplicated().sum()
)

print(
    "Remaining test orders:",
    cleaned["is_test"]
    .astype(str)
    .str.strip()
    .str.lower()
    .isin(["true", "1", "yes", "y"])
    .sum()
)

print("\nFinal city distribution:")
print(cleaned["city"].value_counts(dropna=False))

print("\n========== DATA CLEANING COMPLETED ==========")
