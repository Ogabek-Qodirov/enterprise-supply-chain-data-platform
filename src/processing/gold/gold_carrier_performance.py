
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[3]

GOLD_FILE = (
    PROJECT_ROOT
    / "data"
    / "gold"
    / "carrier"
    / "gold_carrier_performance.parquet"
)


def validate_carrier_performance():
    """Validate the Gold carrier performance dataset."""

    print("=" * 70)
    print("GOLD CARRIER PERFORMANCE DATA QUALITY REPORT")
    print("=" * 70)

    if not GOLD_FILE.exists():
        raise FileNotFoundError(
            f"Gold dataset not found: {GOLD_FILE}"
        )

    df = pd.read_parquet(GOLD_FILE)

    required_columns = [
        "carrier_id",
        "carrier_name",
        "total_shipments",
        "delivered_shipments",
        "on_time_deliveries",
        "late_deliveries",
        "avg_delivery_time_hours",
        "on_time_delivery_rate",
    ]

    failed_checks = 0

    # 1. Required columns
    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        print(f"FAIL | Missing columns: {missing_columns}")
        failed_checks += 1
    else:
        print("PASS | Required columns exist")

    if missing_columns:
        print("\nVALIDATION FAILED")
        raise ValueError("Required columns are missing")

    # 2. Carrier primary key
    duplicate_ids = df["carrier_id"].duplicated().sum()
    missing_ids = df["carrier_id"].isna().sum()

    if duplicate_ids == 0 and missing_ids == 0:
        print("PASS | Carrier IDs are unique and not NULL")
    else:
        print(
            f"FAIL | Duplicate IDs: {duplicate_ids}, "
            f"Missing IDs: {missing_ids}"
        )
        failed_checks += 1

    # 3. Required numeric counts
    count_columns = [
        "total_shipments",
        "delivered_shipments",
        "on_time_deliveries",
        "late_deliveries",
    ]

    counts_valid = (
        df[count_columns].notna().all().all()
        and (df[count_columns] >= 0).all().all()
    )

    if counts_valid:
        print("PASS | Shipment counts are non-NULL and non-negative")
    else:
        print("FAIL | Invalid shipment counts")
        failed_checks += 1

    # 4. Delivery count consistency
    delivery_counts_valid = (
        df["on_time_deliveries"]
        + df["late_deliveries"]
        == df["delivered_shipments"]
    ).all()

    if delivery_counts_valid:
        print("PASS | On-time + late = delivered shipments")
    else:
        print("FAIL | Delivery count inconsistency")
        failed_checks += 1

    # 5. Delivered shipments cannot exceed total shipments
    shipment_counts_valid = (
        df["delivered_shipments"]
        <= df["total_shipments"]
    ).all()

    if shipment_counts_valid:
        print("PASS | Delivered shipments do not exceed total shipments")
    else:
        print("FAIL | Delivered shipments exceed total shipments")
        failed_checks += 1

    # 6. On-time delivery rate
    expected_rate = (
        df["on_time_deliveries"]
        / df["delivered_shipments"].replace(0, pd.NA)
        * 100
    )

    rate_valid = (
        df["on_time_delivery_rate"].isna()
        & expected_rate.isna()
    ) | (
        (
            df["on_time_delivery_rate"]
            - expected_rate
        ).abs() < 0.000001
    )

    if rate_valid.all():
        print("PASS | On-time delivery rate is correctly calculated")
    else:
        print("FAIL | Incorrect on-time delivery rate")
        failed_checks += 1

    # 7. Delivery duration
    duration = df["avg_delivery_time_hours"]

    duration_valid = (
        duration.isna()
        | (
            duration.notna()
            & (duration >= 0)
        )
    ).all()

    if duration_valid:
        print("PASS | Average delivery time is NULL or non-negative")
    else:
        print("FAIL | Invalid average delivery time")
        failed_checks += 1

    # Final report
    print("\n" + "=" * 70)
    print(f"Carriers checked: {len(df)}")
    print(f"Failed checks: {failed_checks}")

    if failed_checks == 0:
        print("RESULT: ALL CARRIER PERFORMANCE CHECKS PASSED")
    else:
        print("RESULT: CARRIER PERFORMANCE VALIDATION FAILED")
        raise ValueError(
            f"{failed_checks} validation checks failed"
        )


if __name__ == "__main__":
    validate_carrier_performance()
