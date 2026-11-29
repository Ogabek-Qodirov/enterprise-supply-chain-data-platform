
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[3]
GOLD_DIR = PROJECT_ROOT / "data" / "gold"

SUMMARY_PATH = (
    GOLD_DIR / "executive" / "gold_executive_summary.parquet"
)


def validate_executive_summary():
    print("=" * 65)
    print("GOLD EXECUTIVE SUMMARY VALIDATION")
    print("=" * 65)

    assert SUMMARY_PATH.exists(), (
        f"Executive Summary not found: {SUMMARY_PATH}"
    )

    summary = pd.read_parquet(SUMMARY_PATH)

    assert len(summary) == 1, (
        f"Expected 1 row, found {len(summary)}"
    )
    print("PASS | One company-wide summary row")

    required_columns = [
        "total_orders",
        "fulfilled_orders",
        "pending_orders",
        "fulfillment_rate_pct",
        "total_revenue",
        "total_operating_cost",
        "total_shipping_cost",
        "total_cost",
        "financial_result",
        "total_shipments",
        "delivered_shipments",
        "on_time_deliveries",
        "late_deliveries",
        "on_time_delivery_rate_pct",
        "total_inventory_units",
        "estimated_inventory_retail_value",
        "total_warehouses",
        "completed_handoffs",
        "on_time_handoffs",
        "late_handoffs",
        "on_time_handoff_rate_pct",
    ]

    missing_columns = [
        column for column in required_columns
        if column not in summary.columns
    ]

    assert not missing_columns, (
        f"Missing columns: {missing_columns}"
    )
    print("PASS | Required columns")

    row = summary.iloc[0]

    # Order fulfillment reconciliation
    assert (
        row["fulfilled_orders"] + row["pending_orders"]
        == row["total_orders"]
    )
    print("PASS | Order count reconciliation")

    expected_fulfillment_rate = (
        row["fulfilled_orders"] / row["total_orders"] * 100
    )

    assert abs(
        row["fulfillment_rate_pct"]
        - expected_fulfillment_rate
    ) < 0.01
    print("PASS | Fulfillment rate calculation")

    # Financial reconciliation
    assert abs(
        row["total_cost"]
        - (
            row["total_operating_cost"]
            + row["total_shipping_cost"]
        )
    ) < 0.01
    print("PASS | Total cost calculation")

    assert abs(
        row["financial_result"]
        - (row["total_revenue"] - row["total_cost"])
    ) < 0.01
    print("PASS | Financial result calculation")

    # Carrier reconciliation
    assert (
        row["on_time_deliveries"] + row["late_deliveries"]
        == row["delivered_shipments"]
    )
    print("PASS | Delivery count reconciliation")

    expected_delivery_rate = (
        row["on_time_deliveries"]
        / row["delivered_shipments"]
        * 100
    )

    assert abs(
        row["on_time_delivery_rate_pct"]
        - expected_delivery_rate
    ) < 0.01
    print("PASS | On-time delivery rate")

    # Warehouse handoff reconciliation
    assert (
        row["on_time_handoffs"] + row["late_handoffs"]
        == row["completed_handoffs"]
    )
    print("PASS | Handoff count reconciliation")

    if row["completed_handoffs"] > 0:
        expected_handoff_rate = (
            row["on_time_handoffs"]
            / row["completed_handoffs"]
            * 100
        )

        assert abs(
            row["on_time_handoff_rate_pct"]
            - expected_handoff_rate
        ) < 0.01
    else:
        assert pd.isna(row["on_time_handoff_rate_pct"])

    print("PASS | On-time handoff rate")

    # Cross-check against source Gold datasets
    order_source = pd.read_parquet(
        GOLD_DIR / "orders"
        / "gold_order_fulfillment_summary.parquet"
    ).iloc[0]

    financial_source = pd.read_parquet(
        GOLD_DIR / "financial"
        / "gold_warehouse_financial_performance.parquet"
    )

    carrier_source = pd.read_parquet(
        GOLD_DIR / "carrier"
        / "gold_carrier_performance.parquet"
    )

    inventory_source = pd.read_parquet(
        GOLD_DIR / "inventory"
        / "gold_inventory_performance.parquet"
    )

    warehouse_source = pd.read_parquet(
        GOLD_DIR / "warehouse"
        / "gold_warehouse_performance.parquet"
    )

    assert row["total_orders"] == order_source["total_orders"]
    assert row["fulfilled_orders"] == order_source["fulfilled_orders"]
    print("PASS | Order summary source reconciliation")

    assert abs(
        row["total_revenue"]
        - financial_source["total_revenue"].sum()
    ) < 0.01

    assert abs(
        row["total_cost"]
        - financial_source["total_cost"].sum()
    ) < 0.01
    print("PASS | Financial source reconciliation")

    assert (
        row["total_shipments"]
        == carrier_source["total_shipments"].sum()
    )

    assert (
        row["delivered_shipments"]
        == carrier_source["delivered_shipments"].sum()
    )
    print("PASS | Carrier source reconciliation")

    assert (
        row["total_inventory_units"]
        == inventory_source["quantity_on_hand"].sum()
    )

    assert abs(
        row["estimated_inventory_retail_value"]
        - inventory_source["estimated_retail_value"].sum()
    ) < 0.01
    print("PASS | Inventory source reconciliation")

    assert (
        row["total_warehouses"]
        == warehouse_source["warehouse_id"].nunique()
    )
    print("PASS | Warehouse source reconciliation")

    print("-" * 65)
    print("RESULT: ALL EXECUTIVE SUMMARY CHECKS PASSED")
    print("=" * 65)


if __name__ == "__main__":
    validate_executive_summary()
