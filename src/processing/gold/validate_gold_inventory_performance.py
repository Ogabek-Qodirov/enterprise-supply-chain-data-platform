
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[3]
GOLD_DIR = PROJECT_ROOT / "data" / "gold" / "inventory"

FILE_PATH = GOLD_DIR / "gold_inventory_performance.parquet"


def validate_inventory_performance():
    print("=" * 65)
    print("GOLD INVENTORY PERFORMANCE VALIDATION")
    print("=" * 65)

    if not FILE_PATH.exists():
        raise FileNotFoundError(f"Gold file not found: {FILE_PATH}")

    df = pd.read_parquet(FILE_PATH)

    required_columns = [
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

    missing_columns = [
        column for column in required_columns
        if column not in df.columns
    ]

    assert not missing_columns, (
        f"Missing columns: {missing_columns}"
    )
    print("PASS | Required columns")

    assert len(df) == 15, (
        f"Expected 15 records, found {len(df)}"
    )
    print(f"PASS | Record count: {len(df)}")

    assert df["warehouse_id"].notna().all()
    assert df["product_id"].notna().all()
    assert df["warehouse_name"].notna().all()
    assert df["product_name"].notna().all()
    print("PASS | Required values are not NULL")

    assert not df.duplicated(
        ["warehouse_id", "product_id"]
    ).any()
    print("PASS | Warehouse-product uniqueness")

    numeric_columns = [
        "quantity_on_hand",
        "unit_price",
        "estimated_retail_value",
        "quantity_sold",
    ]

    for column in numeric_columns:
        assert pd.api.types.is_numeric_dtype(df[column]), (
            f"{column} must be numeric"
        )
        assert df[column].notna().all(), (
            f"{column} contains NULL values"
        )

    assert (df[numeric_columns] >= 0).all().all()
    print("PASS | Numeric values and non-negative checks")

    expected_value = (
        df["quantity_on_hand"] * df["unit_price"]
    ).round(2)

    assert (
        (df["estimated_retail_value"] - expected_value).abs() < 0.01
    ).all()
    print("PASS | Estimated retail value calculation")

    assert pd.to_datetime(
        df["last_updated_at"], errors="coerce"
    ).notna().all()
    print("PASS | Last updated timestamp")

    print("-" * 65)
    print("INVENTORY SUMMARY")
    print(f"Total inventory records: {len(df)}")
    print(f"Total units on hand: {df['quantity_on_hand'].sum()}")
    print(f"Total units sold: {df['quantity_sold'].sum()}")
    print(
        "Estimated total retail value: "
        f"{df['estimated_retail_value'].sum():,.2f}"
    )

    print("-" * 65)
    print("RESULT: ALL INVENTORY CHECKS PASSED")
    print("=" * 65)


def validate_inventory_performance():
    from decimal import Decimal
    from numbers import Number

    print("=" * 65)
    print("GOLD INVENTORY PERFORMANCE VALIDATION")
    print("=" * 65)

    if not FILE_PATH.exists():
        raise FileNotFoundError(f"Gold file not found: {FILE_PATH}")

    df = pd.read_parquet(FILE_PATH)

    required_columns = [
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

    missing_columns = [
        column for column in required_columns
        if column not in df.columns
    ]

    assert not missing_columns, (
        f"Missing columns: {missing_columns}"
    )
    print("PASS | Required columns")

    assert len(df) == 15, (
        f"Expected 15 records, found {len(df)}"
    )
    print(f"PASS | Record count: {len(df)}")

    assert df["warehouse_id"].notna().all()
    assert df["product_id"].notna().all()
    assert df["warehouse_name"].notna().all()
    assert df["product_name"].notna().all()
    print("PASS | Required values are not NULL")

    assert not df.duplicated(
        ["warehouse_id", "product_id"]
    ).any()
    print("PASS | Warehouse-product uniqueness")

    numeric_columns = [
        "quantity_on_hand",
        "unit_price",
        "estimated_retail_value",
        "quantity_sold",
    ]

    for column in numeric_columns:
        assert df[column].notna().all(), (
            f"{column} contains NULL values"
        )

        assert df[column].map(
            lambda value: isinstance(value, (Number, Decimal))
        ).all(), f"{column} must contain numeric values"

        assert df[column].map(
            lambda value: value >= 0
        ).all(), f"{column} contains negative values"

    print("PASS | Numeric values and non-negative checks")

    expected_value = (
        df["quantity_on_hand"].map(Decimal)
        * df["unit_price"].map(Decimal)
    )

    actual_value = df["estimated_retail_value"].map(Decimal)

    assert all(
        abs(actual - expected) < Decimal("0.01")
        for actual, expected in zip(actual_value, expected_value)
    )
    print("PASS | Estimated retail value calculation")

    assert pd.to_datetime(
        df["last_updated_at"], errors="coerce"
    ).notna().all()
    print("PASS | Last updated timestamp")

    print("-" * 65)
    print("INVENTORY SUMMARY")
    print(f"Total inventory records: {len(df)}")
    print(f"Total units on hand: {df['quantity_on_hand'].sum()}")
    print(f"Total units sold: {df['quantity_sold'].sum()}")
    print(
        "Estimated total retail value: "
        f"{df['estimated_retail_value'].sum():,.2f}"
    )

    print("-" * 65)
    print("RESULT: ALL INVENTORY CHECKS PASSED")
    print("=" * 65)


if __name__ == "__main__":
    validate_inventory_performance()
