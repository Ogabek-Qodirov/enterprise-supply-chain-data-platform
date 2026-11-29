
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[3]
SILVER_DIR = PROJECT_ROOT / "data" / "silver"
GOLD_DIR = PROJECT_ROOT / "data" / "gold" / "inventory"


def load_silver_data():
    """Load required datasets from the Silver layer."""

    return {
        "inventory": pd.read_parquet(
            SILVER_DIR / "wms" / "inventory.parquet"
        ),
        "products": pd.read_parquet(
            SILVER_DIR / "oms" / "products.parquet"
        ),
        "order_items": pd.read_parquet(
            SILVER_DIR / "oms" / "order_items.parquet"
        ),
        "warehouses": pd.read_parquet(
            SILVER_DIR / "wms" / "warehouses.parquet"
        ),
    }


def calculate_quantity_sold(order_items):
    """Calculate total ordered quantity for each product."""

    return (
        order_items.groupby("product_id", as_index=False)
        .agg(quantity_sold=("quantity", "sum"))
    )


def build_inventory_performance(data):
    """Build inventory performance at warehouse-product grain."""

    inventory = data["inventory"].copy()
    products = data["products"].copy()
    warehouses = data["warehouses"].copy()
    order_items = data["order_items"].copy()

    quantity_sold = calculate_quantity_sold(order_items)

    result = inventory.merge(
        warehouses[["warehouse_id", "warehouse_name"]],
        on="warehouse_id",
        how="left",
        validate="many_to_one",
    )

    result = result.merge(
        products[
            ["product_id", "product_name", "category", "unit_price"]
        ],
        on="product_id",
        how="left",
        validate="many_to_one",
    )

    result = result.merge(
        quantity_sold,
        on="product_id",
        how="left",
        validate="many_to_one",
    )

    result["quantity_sold"] = (
        result["quantity_sold"].fillna(0).astype("int64")
    )

    result["estimated_retail_value"] = (
        result["quantity"] * result["unit_price"]
    ).round(2)

    result = result.rename(
        columns={"quantity": "quantity_on_hand"}
    )

    result = result[
        [
            "warehouse_id",
            "warehouse_name",
            "product_id",
            "product_name",
            "category",
            "quantity_on_hand",
            "unit_price",
            "estimated_retail_value",
            "quantity_sold",
            "last_updated_at",
        ]
    ]

    return result.sort_values(
        ["warehouse_id", "product_id"]
    ).reset_index(drop=True)


def save_gold_data(df):
    """Save inventory performance dataset as Parquet."""

    GOLD_DIR.mkdir(parents=True, exist_ok=True)

    output_path = GOLD_DIR / "gold_inventory_performance.parquet"

    df.to_parquet(output_path, index=False)

    print("GOLD INVENTORY PERFORMANCE COMPLETED")
    print(f"Records: {len(df)}")
    print(f"Output: {output_path}")


def main():
    data = load_silver_data()

    inventory_performance = build_inventory_performance(data)

    save_gold_data(inventory_performance)


if __name__ == "__main__":
    main()
