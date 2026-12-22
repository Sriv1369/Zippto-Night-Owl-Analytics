import pandas as pd

# Define the location of our dataset
file_path = "data/raw/orders.csv"

# Read the CSV file
orders = pd.read_csv(file_path)

# Display the first 5 rows
print("First 5 rows of the dataset:")
print(orders.head())

# Display the number of rows and columns
print("\nDataset Shape:")
print(orders.shape)

# Display all column names
print("\nColumn Names:")
print(orders.columns.tolist())

# Display information about the dataset
print("\nDataset Information:")
orders.info()

# Additional Data Quality Checks

print("\nMissing Values:")
print(orders.isnull().sum())

print("\nDuplicate Order IDs:")
print(orders["order_id"].duplicated().sum())

print("\nOrder Status Distribution:")
print(orders["status"].value_counts())

print("\nTest Orders:")
print(orders["is_test"].value_counts())

print("\nNegative Values Check:")
print(orders[["gmv", "discount", "delivery_fee"]].lt(0).sum())

print("\nDate Range:")
print(orders["created_at"].min())
print(orders["created_at"].max())

# Investigate duplicate order IDs
print("\nDuplicate Order ID Samples:")
duplicates = orders[orders["order_id"].duplicated(keep=False)]
print(duplicates.sort_values("order_id").head(10))

print("\nNumber of order IDs appearing more than once:")
print(orders["order_id"].value_counts().gt(1).sum())


# Investigate negative GMV records
print("\nNegative GMV Samples:")
negative_gmv = orders[orders["gmv"] < 0]
print(negative_gmv.head(10))

print("\nNegative GMV by Status:")
print(negative_gmv["status"].value_counts())


# Check missing delivery time by status
print("\nMissing Delivery Time by Status:")
print(
    orders.groupby("status")["delivered_minutes"]
    .apply(lambda x: x.isnull().sum())
)


# Check duplicate complete rows
print("\nCompletely Duplicate Rows:")
print(orders.duplicated().sum())

# Investigate non-identical duplicate orders

duplicate_orders = orders[
    orders["order_id"].duplicated(keep=False)
].copy()

# Find order IDs that have different values across rows
different_duplicate_ids = (
    duplicate_orders
    .groupby("order_id")
    .nunique(dropna=False)
    .gt(1)
    .any(axis=1)
)

print("\nDuplicate IDs with Different Data:")
print(different_duplicate_ids.sum())

# Display sample records
sample_ids = different_duplicate_ids[
    different_duplicate_ids
].index[:10]

print("\nSample Non-identical Duplicate Records:")
print(
    duplicate_orders[
        duplicate_orders["order_id"].isin(sample_ids)
    ].to_string(index=False)
)

# Check differences in important business fields

business_columns = [
    "customer_id",
    "store_id",
    "rider_id",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promo_code",
    "promised_minutes",
    "delivered_minutes",
    "is_test"
]

business_duplicates = (
    orders.groupby("order_id")[business_columns]
    .nunique(dropna=False)
)

# Find order IDs with conflicting business information
conflicts = business_duplicates.gt(1).any(axis=1)

print("\nDuplicate IDs with Business Data Conflicts:")
print(conflicts.sum())

print("\nNumber of Duplicate IDs with Matching Business Data:")
print((~conflicts & business_duplicates.index.isin(
    orders.loc[orders["order_id"].duplicated(False), "order_id"]
)).sum())

print("\nConflicting Order Samples:")
print(business_duplicates[conflicts].head(10))

# Check duplicate records by source system

duplicate_source_check = orders[
    orders["order_id"].duplicated(keep=False)
]

print("\nDuplicate Records by Source System:")
print(duplicate_source_check["source_system"].value_counts())

print("\nSource Systems per Duplicate Order:")
print(
    duplicate_source_check.groupby("order_id")["source_system"]
    .apply(lambda x: ", ".join(sorted(x.unique())))
    .value_counts()
)

print("\nNumber of Records per Order ID:")
print(orders["order_id"].value_counts().value_counts().sort_index())

