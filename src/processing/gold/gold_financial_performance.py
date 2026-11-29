
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[3]

FINANCE_DIR = PROJECT_ROOT / "data" / "silver" / "finance"
OMS_DIR = PROJECT_ROOT / "data" / "silver" / "oms"
TMS_DIR = PROJECT_ROOT / "data" / "silver" / "tms"

GOLD_DIR = PROJECT_ROOT / "data" / "gold" / "financial"


def load_silver_data():
    """Load Finance, OMS and TMS Silver datasets."""

    order_revenue = pd.read_parquet(
        FINANCE_DIR / "order_revenue.parquet"
    )

    warehouse_expenses = pd.read_parquet(
        FINANCE_DIR / "warehouse_expenses.parquet"
    )

    shipping_costs = pd.read_parquet(
        FINANCE_DIR / "shipping_costs.parquet"
    )

    orders = pd.read_parquet(
        OMS_DIR / "orders.parquet"
    )

    shipments = pd.read_parquet(
        TMS_DIR / "shipments.parquet"
    )

    return {
        "order_revenue": order_revenue,
        "warehouse_expenses": warehouse_expenses,
        "shipping_costs": shipping_costs,
        "orders": orders,
        "shipments": shipments,
    }


def build_order_financial_performance(data):
    """Build financial metrics at order level."""

    revenue = data["order_revenue"].copy()
    shipments = data["shipments"].copy()
    shipping_costs = data["shipping_costs"].copy()
    orders = data["orders"].copy()

    # Aggregate revenue by order.
    order_revenue = (
        revenue
        .groupby("order_id", as_index=False)
        .agg(
            revenue_amount=("revenue_amount", "sum")
        )
    )

    # Connect orders with their shipments.
    order_shipments = shipments[
        ["shipment_id", "order_id"]
    ].copy()

    # Aggregate all shipping charges by shipment.
    shipment_costs = (
        shipping_costs
        .groupby("shipment_id", as_index=False)
        .agg(
            shipping_cost=("shipping_amount", "sum")
        )
    )

    # Attach shipping costs to orders.
    order_shipping = order_shipments.merge(
        shipment_costs,
        on="shipment_id",
        how="left",
        validate="one_to_one",
    )

    order_shipping = (
        order_shipping
        .groupby("order_id", as_index=False)
        .agg(
            shipping_cost=("shipping_cost", "sum")
        )
    )

    # Start with all orders.
    result = orders[
        ["order_id", "customer_id", "order_status"]
    ].copy()

    result = result.merge(
        order_revenue,
        on="order_id",
        how="left",
        validate="one_to_one",
    )

    result = result.merge(
        order_shipping,
        on="order_id",
        how="left",
        validate="one_to_one",
    )

    result["revenue_amount"] = (
        result["revenue_amount"].fillna(0)
    )

    result["shipping_cost"] = (
        result["shipping_cost"].fillna(0)
    )

    # This is contribution after shipping only,
    # not full net profit.
    result["contribution_after_shipping"] = (
        result["revenue_amount"]
        - result["shipping_cost"]
    )

    result["contribution_margin_pct"] = (
        result["contribution_after_shipping"]
        / result["revenue_amount"].replace(0, pd.NA)
        * 100
    )

    return result


def build_warehouse_financial_performance(data):
    """Build financial metrics at warehouse level."""

    orders = data["orders"].copy()
    shipments = data["shipments"].copy()
    revenue = data["order_revenue"].copy()
    expenses = data["warehouse_expenses"].copy()
    shipping_costs = data["shipping_costs"].copy()

    # Connect each order with its warehouse.
    order_warehouse = shipments[
        ["order_id", "warehouse_id", "shipment_id"]
    ].copy()

    # Aggregate revenue by order.
    order_revenue = (
        revenue
        .groupby("order_id", as_index=False)
        .agg(
            revenue_amount=("revenue_amount", "sum")
        )
    )

    # Attach order revenue to its warehouse.
    warehouse_revenue = order_warehouse.merge(
        order_revenue,
        on="order_id",
        how="left",
        validate="one_to_one",
    )

    warehouse_revenue = (
        warehouse_revenue
        .groupby("warehouse_id", as_index=False)
        .agg(
            total_revenue=("revenue_amount", "sum")
        )
    )

    # Aggregate warehouse operating expenses.
    warehouse_operating_cost = (
        expenses
        .groupby("warehouse_id", as_index=False)
        .agg(
            warehouse_operating_cost=(
                "expense_amount",
                "sum",
            )
        )
    )

    # Connect shipping costs to warehouses.
    shipment_costs = (
        shipping_costs
        .groupby("shipment_id", as_index=False)
        .agg(
            shipping_cost=("shipping_amount", "sum")
        )
    )

    warehouse_shipping = order_warehouse.merge(
        shipment_costs,
        on="shipment_id",
        how="left",
        validate="one_to_one",
    )

    warehouse_shipping = (
        warehouse_shipping
        .groupby("warehouse_id", as_index=False)
        .agg(
            total_shipping_cost=("shipping_cost", "sum")
        )
    )

    # Start with every warehouse represented in shipments
    # or expenses. The source has no separate warehouse
    # dimension in this financial dataset.
    warehouse_ids = pd.DataFrame({
        "warehouse_id": sorted(
            set(order_warehouse["warehouse_id"])
            | set(expenses["warehouse_id"])
        )
    })

    result = warehouse_ids.merge(
        warehouse_revenue,
        on="warehouse_id",
        how="left",
    )

    result = result.merge(
        warehouse_operating_cost,
        on="warehouse_id",
        how="left",
    )

    result = result.merge(
        warehouse_shipping,
        on="warehouse_id",
        how="left",
    )

    financial_columns = [
        "total_revenue",
        "warehouse_operating_cost",
        "total_shipping_cost",
    ]

    result[financial_columns] = (
        result[financial_columns].fillna(0)
    )

    result["total_cost"] = (
        result["warehouse_operating_cost"]
        + result["total_shipping_cost"]
    )

    result["financial_result"] = (
        result["total_revenue"]
        - result["total_cost"]
    )

    result["financial_margin_pct"] = (
        result["financial_result"]
        / result["total_revenue"].replace(0, pd.NA)
        * 100
    )

    return result


def build_financial_performance(data):
    """Build both order-level and warehouse-level datasets."""

    order_result = build_order_financial_performance(data)

    warehouse_result = (
        build_warehouse_financial_performance(data)
    )

    return order_result, warehouse_result


if __name__ == "__main__":
    data = load_silver_data()

    order_result, warehouse_result = (
        build_financial_performance(data)
    )

    GOLD_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    order_path = (
        GOLD_DIR / "gold_order_financial_performance.parquet"
    )

    warehouse_path = (
        GOLD_DIR / "gold_warehouse_financial_performance.parquet"
    )

    order_result.to_parquet(
        order_path,
        index=False,
    )

    warehouse_result.to_parquet(
        warehouse_path,
        index=False,
    )

    print("=" * 70)
    print("GOLD FINANCIAL PERFORMANCE COMPLETED")
    print("=" * 70)

    print("\nORDER FINANCIAL PERFORMANCE:")
    print(order_result.to_string(index=False))

    print("\nWAREHOUSE FINANCIAL PERFORMANCE:")
    print(warehouse_result.to_string(index=False))

    print(f"\nOrder output: {order_path}")
    print(f"Warehouse output: {warehouse_path}")
