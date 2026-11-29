
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[3]
GOLD_DIR = PROJECT_ROOT / "data" / "gold" / "orders"

DETAILS_FILE = GOLD_DIR / "gold_order_fulfillment_details.parquet"
SUMMARY_FILE = GOLD_DIR / "gold_order_fulfillment_summary.parquet"


def validate_order_fulfillment():
    """Validate Gold order fulfillment datasets."""

    print("=" * 70)
    print("GOLD ORDER FULFILLMENT DATA QUALITY REPORT")
    print("=" * 70)

    if not DETAILS_FILE.exists():
        raise FileNotFoundError(DETAILS_FILE)

    if not SUMMARY_FILE.exists():
        raise FileNotFoundError(SUMMARY_FILE)

    details = pd.read_parquet(DETAILS_FILE)
    summary = pd.read_parquet(SUMMARY_FILE)

    failed_checks = 0

    def report(check_name, passed):
        nonlocal failed_checks

        if passed:
            print(f"PASS | {check_name}")
        else:
            print(f"FAIL | {check_name}")
            failed_checks += 1

    # 1. Required columns
    required_detail_columns = [
        "order_id",
        "order_timestamp",
        "carrier_handoff_at",
        "is_fulfilled",
        "fulfillment_time_minutes",
        "fulfillment_status",
    ]

    required_summary_columns = [
        "total_orders",
        "fulfilled_orders",
        "pending_orders",
        "fulfillment_rate",
        "avg_fulfillment_time_minutes",
    ]

    report(
        "Details required columns exist",
        set(required_detail_columns).issubset(details.columns),
    )

    report(
        "Summary required columns exist",
        set(required_summary_columns).issubset(summary.columns),
    )

    if (
        not set(required_detail_columns).issubset(details.columns)
        or not set(required_summary_columns).issubset(summary.columns)
    ):
        raise ValueError("Required columns are missing")

    # 2. Primary key
    report(
        "Order IDs are unique and not NULL",
        (
            details["order_id"].notna().all()
            and details["order_id"].is_unique
        ),
    )

    # 3. Fulfillment status consistency
    status_valid = (
        (
            details["is_fulfilled"]
            & (details["fulfillment_status"] == "Fulfilled")
        )
        |
        (
            ~details["is_fulfilled"]
            & (details["fulfillment_status"] == "Pending")
        )
    ).all()

    report(
        "Fulfillment status matches handoff availability",
        status_valid,
    )

    # 4. Fulfillment timestamp consistency
    timestamp_valid = (
        details["is_fulfilled"]
        == details["carrier_handoff_at"].notna()
    ).all()

    report(
        "Fulfillment flag matches handoff timestamp",
        timestamp_valid,
    )

    # 5. Fulfillment duration
    duration = details["fulfillment_time_minutes"]

    duration_valid = (
        duration.isna()
        | (duration >= 0)
    ).all()

    report(
        "Fulfillment duration is NULL or non-negative",
        duration_valid,
    )

    completed_duration_valid = (
        details.loc[
            details["is_fulfilled"],
            "fulfillment_time_minutes",
        ].notna().all()
    )

    report(
        "Fulfilled orders have a duration",
        completed_duration_valid,
    )

    # 6. Summary row count
    report(
        "Summary contains exactly one row",
        len(summary) == 1,
    )

    if len(summary) != 1:
        raise ValueError("Summary must contain exactly one row")

    summary_row = summary.iloc[0]

    # 7. Summary counts
    total_orders = details["order_id"].nunique()
    fulfilled_orders = int(details["is_fulfilled"].sum())
    pending_orders = total_orders - fulfilled_orders

    report(
        "Total orders match details",
        summary_row["total_orders"] == total_orders,
    )

    report(
        "Fulfilled orders match details",
        summary_row["fulfilled_orders"] == fulfilled_orders,
    )

    report(
        "Pending orders match details",
        summary_row["pending_orders"] == pending_orders,
    )

    # 8. Fulfillment rate
    expected_rate = (
        fulfilled_orders / total_orders * 100
        if total_orders > 0
        else 0
    )

    report(
        "Fulfillment rate is correctly calculated",
        abs(
            summary_row["fulfillment_rate"] - expected_rate
        ) < 0.000001,
    )

    # 9. Average fulfillment time
    expected_average = duration.mean()
    actual_average = summary_row[
        "avg_fulfillment_time_minutes"
    ]

    if pd.isna(expected_average):
        average_valid = pd.isna(actual_average)
    else:
        average_valid = (
            pd.notna(actual_average)
            and abs(actual_average - expected_average) < 0.000001
        )

    report(
        "Average fulfillment time matches details",
        average_valid,
    )

    # Final report
    print("\n" + "=" * 70)
    print(f"Orders checked: {len(details)}")
    print(f"Failed checks: {failed_checks}")

    if failed_checks == 0:
        print("RESULT: ALL ORDER FULFILLMENT CHECKS PASSED")
    else:
        print("RESULT: ORDER FULFILLMENT VALIDATION FAILED")
        raise ValueError(
            f"{failed_checks} validation checks failed"
        )


if __name__ == "__main__":
    validate_order_fulfillment()