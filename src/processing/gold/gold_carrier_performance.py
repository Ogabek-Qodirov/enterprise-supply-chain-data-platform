
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[3]
SILVER_DIR = PROJECT_ROOT / "data" / "silver" / "tms"
GOLD_DIR = PROJECT_ROOT / "data" / "gold" / "carrier"


def load_silver_data():
    """Load required TMS Silver datasets."""

    carriers = pd.read_parquet(
        SILVER_DIR / "carriers.parquet"
    )

    shipments = pd.read_parquet(
        SILVER_DIR / "shipments.parquet"
    )

    delivery_events = pd.read_parquet(
        SILVER_DIR / "delivery_events.parquet"
    )

    return {
        "carriers": carriers,
        "shipments": shipments,
        "delivery_events": delivery_events,
    }


def calculate_delivery_metrics(delivery_events):
    """Calculate actual delivery duration per shipment."""

    events = delivery_events.copy()

    events["event_type"] = (
        events["event_type"]
        .astype("string")
        .str.strip()
        .str.lower()
    )

    pickup_events = events[
        events["event_type"] == "picked_up"
    ][["shipment_id", "event_timestamp"]]

    delivered_events = events[
        events["event_type"] == "delivered"
    ][["shipment_id", "event_timestamp"]]

    pickup_times = (
        pickup_events
        .groupby("shipment_id")["event_timestamp"]
        .min()
        .rename("pickup_at")
    )

    delivery_times = (
        delivered_events
        .groupby("shipment_id")["event_timestamp"]
        .min()
        .rename("delivered_at")
    )

    shipment_times = pd.concat(
        [pickup_times, delivery_times],
        axis=1,
    ).reset_index()

    shipment_times["delivery_time_hours"] = (
        shipment_times["delivered_at"]
        - shipment_times["pickup_at"]
    ).dt.total_seconds() / 3600

    shipment_times.loc[
        shipment_times["delivery_time_hours"] < 0,
        "delivery_time_hours",
    ] = pd.NA

    return shipment_times


def calculate_carrier_performance(
    carriers,
    shipments,
    delivery_events,
):
    """Build one business performance row per carrier."""

    shipments = shipments.copy()

    shipments["actual_delivery_at"] = pd.to_datetime(
        shipments["actual_delivery_at"]
    )

    shipments["expected_delivery_at"] = pd.to_datetime(
        shipments["expected_delivery_at"]
    )

    shipments["delivered"] = (
        shipments["actual_delivery_at"].notna()
    )

    shipments["on_time"] = (
        shipments["delivered"]
        & (
            shipments["actual_delivery_at"]
            <= shipments["expected_delivery_at"]
        )
    )

    shipments["late"] = (
        shipments["delivered"]
        & (
            shipments["actual_delivery_at"]
            > shipments["expected_delivery_at"]
        )
    )

    shipment_metrics = calculate_delivery_metrics(
        delivery_events
    )

    shipments = shipments.merge(
        shipment_metrics[
            ["shipment_id", "delivery_time_hours"]
        ],
        on="shipment_id",
        how="left",
        validate="one_to_one",
    )

    carrier_metrics = (
        shipments
        .groupby("carrier_id")
        .agg(
            total_shipments=(
                "shipment_id",
                "nunique",
            ),
            delivered_shipments=(
                "delivered",
                "sum",
            ),
            on_time_deliveries=(
                "on_time",
                "sum",
            ),
            late_deliveries=(
                "late",
                "sum",
            ),
            avg_delivery_time_hours=(
                "delivery_time_hours",
                "mean",
            ),
        )
        .reset_index()
    )

    result = carriers.merge(
        carrier_metrics,
        on="carrier_id",
        how="left",
        validate="one_to_one",
    )

    count_columns = [
        "total_shipments",
        "delivered_shipments",
        "on_time_deliveries",
        "late_deliveries",
    ]

    result[count_columns] = (
        result[count_columns]
        .fillna(0)
        .astype("int64")
    )

    result["on_time_delivery_rate"] = (
        result["on_time_deliveries"]
        / result["delivered_shipments"]
        * 100
    )

    result.loc[
        result["delivered_shipments"] == 0,
        "on_time_delivery_rate",
    ] = pd.NA

    return result


def build_carrier_performance(data):
    """Build the final Gold carrier performance dataset."""

    result = calculate_carrier_performance(
        carriers=data["carriers"],
        shipments=data["shipments"],
        delivery_events=data["delivery_events"],
    )

    return result


if __name__ == "__main__":
    data = load_silver_data()

    result = build_carrier_performance(data)

    GOLD_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path = (
        GOLD_DIR / "gold_carrier_performance.parquet"
    )

    result.to_parquet(
        output_path,
        index=False,
    )

    print("=" * 70)
    print("GOLD CARRIER PERFORMANCE COMPLETED")
    print("=" * 70)

    print(f"Carriers: {len(result)}")
    print(f"Output: {output_path}")

    print("\nCARRIER PERFORMANCE:")
    print(result.to_string(index=False))
