
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[3]

SILVER_DIR = PROJECT_ROOT / "data" / "silver"
GOLD_DIR = PROJECT_ROOT / "data" / "gold" / "orders"


def load_silver_data():
    """Load OMS orders and WMS warehouse events."""

    orders = pd.read_parquet(
        SILVER_DIR / "oms" / "orders.parquet"
    )

    warehouse_events = pd.read_parquet(
        SILVER_DIR / "wms" / "warehouse_events.parquet"
    )

    return {
        "orders": orders,
        "warehouse_events": warehouse_events,
    }


def calculate_order_fulfillment(orders, warehouse_events):
    """Calculate fulfillment metrics for every order."""

    orders = orders.copy()
    events = warehouse_events.copy()

    orders["order_timestamp"] = pd.to_datetime(
        orders["order_timestamp"]
    )

    events["event_timestamp"] = pd.to_datetime(
        events["event_timestamp"]
    )

    events["event_type"] = (
        events["event_type"]
        .astype("string")
        .str.strip()
        .str.lower()
    )

    # Extract carrier handoff events.
    handoff_events = events[
        events["event_type"] == "carrier_handoff"
    ].copy()

    # One handoff timestamp per order.
    handoff_times = (
        handoff_events
        .groupby("order_id")["event_timestamp"]
        .min()
        .rename("carrier_handoff_at")
        .reset_index()
    )

    # Attach handoff timestamp to each order.
    result = orders.merge(
        handoff_times,
        on="order_id",
        how="left",
        validate="one_to_one",
    )

    # Determine fulfillment status.
    result["is_fulfilled"] = (
        result["carrier_handoff_at"].notna()
    )

    # Calculate fulfillment duration.
    result["fulfillment_time_minutes"] = (
        result["carrier_handoff_at"]
        - result["order_timestamp"]
    ).dt.total_seconds() / 60

    # Negative durations are invalid.
    result.loc[
        result["fulfillment_time_minutes"] < 0,
        "fulfillment_time_minutes",
    ] = pd.NA

    # Build order-level fulfillment dataset.
    result["fulfillment_status"] = (
        result["is_fulfilled"]
        .map({
            True: "Fulfilled",
            False: "Pending",
        })
    )

    return result


def build_order_fulfillment(data):
    """Build the Gold order fulfillment dataset."""

    result = calculate_order_fulfillment(
        orders=data["orders"],
        warehouse_events=data["warehouse_events"],
    )

    total_orders = result["order_id"].nunique()

    fulfilled_orders = (
        result.loc[
            result["is_fulfilled"],
            "order_id",
        ].nunique()
    )

    pending_orders = total_orders - fulfilled_orders

    fulfillment_rate = (
        fulfilled_orders / total_orders * 100
        if total_orders > 0
        else 0
    )

    avg_fulfillment_time = (
        result["fulfillment_time_minutes"].mean()
    )

    summary = pd.DataFrame([
        {
            "total_orders": total_orders,
            "fulfilled_orders": fulfilled_orders,
            "pending_orders": pending_orders,
            "fulfillment_rate": fulfillment_rate,
            "avg_fulfillment_time_minutes": (
                avg_fulfillment_time
            ),
        }
    ])

    return result, summary


if __name__ == "__main__":
    data = load_silver_data()

    order_details, summary = build_order_fulfillment(data)

    GOLD_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    details_path = (
        GOLD_DIR / "gold_order_fulfillment_details.parquet"
    )

    summary_path = (
        GOLD_DIR / "gold_order_fulfillment_summary.parquet"
    )

    order_details.to_parquet(
        details_path,
        index=False,
    )

    summary.to_parquet(
        summary_path,
        index=False,
    )

    print("=" * 70)
    print("GOLD ORDER FULFILLMENT COMPLETED")
    print("=" * 70)

    print(f"Total orders: {summary.iloc[0]['total_orders']}")
    print(f"Fulfilled orders: {summary.iloc[0]['fulfilled_orders']}")
    print(f"Pending orders: {summary.iloc[0]['pending_orders']}")
    print(
        f"Fulfillment rate: "
        f"{summary.iloc[0]['fulfillment_rate']:.2f}%"
    )
    print(
        f"Average fulfillment time: "
        f"{summary.iloc[0]['avg_fulfillment_time_minutes']:.2f} minutes"
    )

    print("\nORDER DETAILS:")
    print(order_details.to_string(index=False))

    print("\nSUMMARY:")
    print(summary.to_string(index=False))

    print(f"\nDetails output: {details_path}")
    print(f"Summary output: {summary_path}")
