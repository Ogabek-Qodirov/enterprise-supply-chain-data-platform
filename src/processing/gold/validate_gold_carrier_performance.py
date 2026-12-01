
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

SILVER_FILE = (
    PROJECT_ROOT
    / "data"
    / "silver"
    / "tms"
    / "shipments.parquet"
)


def validate_carrier_performance():
    print("=" * 70)
    print("CARRIER PERFORMANCE VALIDATION")
    print("=" * 70)

    errors = []

    # 1. Check files
    for file_path in [GOLD_FILE, SILVER_FILE]:
        if not file_path.exists():
            errors.append(f"Missing file: {file_path}")

    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        return False

    # 2. Load datasets
    gold = pd.read_parquet(GOLD_FILE)
    shipments = pd.read_parquet(SILVER_FILE)

    required_columns = [
        "carrier_id",
        "total_shipments",
        "delivered_shipments",
        "on_time_deliveries",
        "late_deliveries",
        "avg_delivery_time_hours",
        "on_time_delivery_rate",
    ]

    missing_columns = [
        column for column in required_columns
        if column not in gold.columns
    ]

    if missing_columns:
        errors.append(f"Missing columns: {missing_columns}")
    else:
        print("PASS: Required columns exist")

    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        return False

    # 3. Unique carrier IDs
    if gold["carrier_id"].is_unique:
        print("PASS: Carrier IDs are unique")
    else:
        errors.append("Duplicate carrier IDs")

    # 4. Shipment counts
    if (gold["total_shipments"] >= gold["delivered_shipments"]).all():
        print("PASS: Delivered shipments do not exceed total shipments")
    else:
        errors.append("Invalid shipment counts")

    # 5. Delivery counts
    if (
        gold["delivered_shipments"]
        == gold["on_time_deliveries"] + gold["late_deliveries"]
    ).all():
        print("PASS: Delivery counts reconcile")
    else:
        errors.append("Delivery counts do not reconcile")

    # 6. On-time delivery rate
    expected_rate = (
        gold["on_time_deliveries"]
        .div(gold["delivered_shipments"].replace(0, float("nan")))
        * 100
    ).round(2)

    actual_rate = gold["on_time_delivery_rate"].round(2)

    rate_matches = (
        expected_rate.isna() & actual_rate.isna()
    ) | (
        (expected_rate - actual_rate).abs() <= 0.01
    )

    if rate_matches.all():
        print("PASS: On-time delivery rates are correct")
    else:
        errors.append("Incorrect on-time delivery rates")

    # 7. Compare shipment counts with Silver
    expected_counts = (
        shipments.groupby("carrier_id")
        .size()
        .sort_index()
    )

    actual_counts = (
        gold.set_index("carrier_id")["total_shipments"]
        .sort_index()
    )

    if expected_counts.equals(actual_counts):
        print("PASS: Shipment counts match Silver data")
    else:
        errors.append("Shipment counts do not match Silver data")

    # 8. Validate pending shipment calculation
    pending_shipments = (
        gold["total_shipments"] - gold["delivered_shipments"]
    )

    if (pending_shipments >= 0).all():
        print("PASS: Pending shipment calculations are valid")
    else:
        errors.append("Invalid pending shipment counts")

    # 9. Final result
    print()
    print("=" * 70)

    if errors:
        print("CARRIER PERFORMANCE VALIDATION FAILED")

        for error in errors:
            print(f"FAIL: {error}")

        return False

    print("ALL CARRIER PERFORMANCE CHECKS PASSED")
    print("=" * 70)

    return True


if __name__ == "__main__":
    if not validate_carrier_performance():
        raise SystemExit(1)
