
import pandas as pd
from pathlib import Path

# 1. Define project paths
BASE_DIR = Path(__file__).resolve().parent.parent

input_file = BASE_DIR / "data" / "raw" / "orders.csv"
output_file = BASE_DIR / "data" / "processed" / "cleaned_orders.csv"

# 2. Load raw dataset
orders = pd.read_csv(input_file)

print("Original dataset shape:", orders.shape)

# 3. Remove completely identical duplicate rows
orders = orders.drop_duplicates()

print("After removing exact duplicates:", orders.shape)

# 4. Give priority to app records when duplicate order IDs exist
orders["source_priority"] = orders["source_system"].map({
    "app": 1,
    "legacy_pos": 2
})

orders = orders.sort_values(
    by=["order_id", "source_priority"]
)

# 5. Keep one record per order ID
orders = orders.drop_duplicates(
    subset="order_id",
    keep="first"
)

# Remove helper column
orders = orders.drop(columns=["source_priority"])
# Remove test orders
test_mask = (
    orders["is_test"]
    .astype(str)
    .str.strip()
    .str.lower()
    .isin(["true", "1", "yes"])
)

print("Test orders removed:", test_mask.sum())

orders = orders.loc[~test_mask].copy()

print("Rows after removing test orders:", len(orders))



# 6. Standardize city names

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
    .str.strip()
    .str.lower()
    .replace(city_mapping)
)
# 7. Save cleaned dataset
output_file.parent.mkdir(parents=True, exist_ok=True)

orders.to_csv(output_file, index=False)

# 8. Display cleaning results
print("\nData cleaning completed!")
print("Cleaned dataset shape:", orders.shape)
print("Remaining duplicate order IDs:",
      orders["order_id"].duplicated().sum())

print("\nCity distribution:")
print(orders["city"].value_counts())

print("\nSaved cleaned dataset to:", output_file)
# 9. Final validation

cleaned = pd.read_csv(output_file)

print("\nFinal Validation:")
print("Rows:", len(cleaned))
print("Unique Order IDs:", cleaned["order_id"].nunique())
print("Unique Cities:", cleaned["city"].unique())
print("Test Orders:", cleaned["is_test"].sum())

