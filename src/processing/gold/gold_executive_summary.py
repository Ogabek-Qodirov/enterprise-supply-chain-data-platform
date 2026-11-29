
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[3]
GOLD_DIR = PROJECT_ROOT / "data" / "gold"
OUTPUT_DIR = GOLD_DIR / "executive"


def load_gold_data():
    """Load validated Gold datasets."""

    return {
        "order_summary": pd.read_parquet(
            GOLD_DIR / "orders" / "gold_order_fulfillment_summary.parquet"
        ),
        "warehouse_financial": pd.read_parquet(
            GOLD_DIR / "financial"
            / "gold_warehouse_financial_performance.parquet"
        ),
        "carrier_performance": pd.read_parquet(
            GOLD_DIR / "carrier" / "gold_carrier_performance.parquet"
        ),
        "inventory_performance": pd.read_parquet(
            GOLD_DIR / "inventory" / "gold_inventory_performance.parquet"
        ),
        "warehouse_performance": pd.read_parquet(
            GOLD_DIR / "warehouse" / "gold_warehouse_performance.parquet"
        ),
    }


def safe_rate(numerator, denominator):
    """Calculate percentage safely."""

    if denominator == 0:
        return None

    return round((numerator / denominator) * 100, 2)


def build_executive_summary(data):
    """Build one-row company-wide executive KPI summary."""

    order_summary = data["order_summary"].iloc[0]

    warehouse_financial = data["warehouse_financial"]
    carrier_performance = data["carrier_performance"]
    inventory_performance = data["inventory_performance"]
    warehouse_performance = data["warehouse_performance"]

    # Order fulfillment KPIs
    total_orders = int(order_summary["total_orders"])
    fulfilled_orders = int(order_summary["fulfilled_orders"])
    pending_orders = int(order_summary["pending_orders"])
    fulfillment_rate = float(order_summary["fulfillment_rate"])

    avg_fulfillment_time = order_summary[
        "avg_fulfillment_time_minutes"
    ]

    # Financial KPIs
    total_revenue = warehouse_financial["total_revenue"].sum()
    total_operating_cost = (
        warehouse_financial["warehouse_operating_cost"].sum()
    )
    total_shipping_cost = (
        warehouse_financial["total_shipping_cost"].sum()
    )
    total_cost = warehouse_financial["total_cost"].sum()
    financial_result = warehouse_financial["financial_result"].sum()

    financial_margin = safe_rate(
        financial_result,
        total_revenue,
    )

    # Carrier KPIs
    total_shipments = int(
        carrier_performance["total_shipments"].sum()
    )
    delivered_shipments = int(
        carrier_performance["delivered_shipments"].sum()
    )
    on_time_deliveries = int(
        carrier_performance["on_time_deliveries"].sum()
    )
    late_deliveries = int(
        carrier_performance["late_deliveries"].sum()
    )

    on_time_delivery_rate = safe_rate(
        on_time_deliveries,
        delivered_shipments,
    )

    # Weighted average delivery time
    valid_carriers = carrier_performance[
        carrier_performance["avg_delivery_time_hours"].notna()
    ]

    weighted_delivery_total = (
        valid_carriers["avg_delivery_time_hours"]
        * valid_carriers["delivered_shipments"]
    ).sum()

    weighted_delivery_count = (
        valid_carriers["delivered_shipments"].sum()
    )

    if weighted_delivery_count == 0:
        avg_delivery_time_hours = None
    else:
        avg_delivery_time_hours = round(
            weighted_delivery_total / weighted_delivery_count,
            2,
        )

    # Inventory KPIs
    total_inventory_units = int(
        inventory_performance["quantity_on_hand"].sum()
    )

    estimated_inventory_retail_value = (
        inventory_performance["estimated_retail_value"].sum()
    )

    # Warehouse handoff KPIs
    completed_handoffs = int(
        warehouse_performance["completed_handoffs"].sum()
    )
    on_time_handoffs = int(
        warehouse_performance["on_time_handoffs"].sum()
    )
    late_handoffs = int(
        warehouse_performance["late_handoff_count"].sum()
    )

    on_time_handoff_rate = safe_rate(
        on_time_handoffs,
        completed_handoffs,
    )

    total_warehouses = int(
        warehouse_performance["warehouse_id"].nunique()
    )

    summary = {
        "total_orders": total_orders,
        "fulfilled_orders": fulfilled_orders,
        "pending_orders": pending_orders,
        "fulfillment_rate_pct": fulfillment_rate,
        "avg_fulfillment_time_minutes": avg_fulfillment_time,

        "total_revenue": total_revenue,
        "total_operating_cost": total_operating_cost,
        "total_shipping_cost": total_shipping_cost,
        "total_cost": total_cost,
        "financial_result": financial_result,
        "financial_margin_pct": financial_margin,

        "total_shipments": total_shipments,
        "delivered_shipments": delivered_shipments,
        "on_time_deliveries": on_time_deliveries,
        "late_deliveries": late_deliveries,
        "on_time_delivery_rate_pct": on_time_delivery_rate,
        "avg_delivery_time_hours": avg_delivery_time_hours,

        "total_inventory_units": total_inventory_units,
        "estimated_inventory_retail_value": (
            estimated_inventory_retail_value
        ),

        "total_warehouses": total_warehouses,
        "completed_handoffs": completed_handoffs,
        "on_time_handoffs": on_time_handoffs,
        "late_handoffs": late_handoffs,
        "on_time_handoff_rate_pct": on_time_handoff_rate,
    }

    return pd.DataFrame([summary])


def save_executive_summary(df):
    """Save executive summary as Parquet."""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    output_path = (
        OUTPUT_DIR / "gold_executive_summary.parquet"
    )

    df.to_parquet(output_path, index=False)

    print("GOLD EXECUTIVE SUMMARY COMPLETED")
    print(f"Records: {len(df)}")
    print(f"Output: {output_path}")


def main():
    data = load_gold_data()

    executive_summary = build_executive_summary(data)

    save_executive_summary(executive_summary)

    print("\nEXECUTIVE KPI OVERVIEW")
    print(executive_summary.to_string(index=False))


if __name__ == "__main__":
    main()
