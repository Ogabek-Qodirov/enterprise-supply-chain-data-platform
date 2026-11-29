
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[3]
GOLD_DIR = PROJECT_ROOT / "data" / "gold" / "financial"

ORDER_FILE = GOLD_DIR / "gold_order_financial_performance.parquet"
WAREHOUSE_FILE = GOLD_DIR / "gold_warehouse_financial_performance.parquet"


def validate_financial_performance():
    """Validate order-level and warehouse-level financial datasets."""

    print("=" * 70)
    print("GOLD FINANCIAL PERFORMANCE DATA QUALITY REPORT")
    print("=" * 70)

    if not ORDER_FILE.exists():
        raise FileNotFoundError(ORDER_FILE)

    if not WAREHOUSE_FILE.exists():
        raise FileNotFoundError(WAREHOUSE_FILE)

    orders = pd.read_parquet(ORDER_FILE)
    warehouses = pd.read_parquet(WAREHOUSE_FILE)

    failed_checks = 0

    def report(name, passed):
        nonlocal failed_checks

        if passed:
            print(f"PASS | {name}")
        else:
            print(f"FAIL | {name}")
            failed_checks += 1

    # 1. Required columns
    order_columns = [
        "order_id",
        "revenue_amount",
        "shipping_cost",
        "contribution_after_shipping",
        "contribution_margin_pct",
    ]

    warehouse_columns = [
        "warehouse_id",
        "total_revenue",
        "warehouse_operating_cost",
        "total_shipping_cost",
        "total_cost",
        "financial_result",
        "financial_margin_pct",
    ]

    report(
        "Order dataset required columns exist",
        set(order_columns).issubset(orders.columns),
    )

    report(
        "Warehouse dataset required columns exist",
        set(warehouse_columns).issubset(warehouses.columns),
    )

    if (
        not set(order_columns).issubset(orders.columns)
        or not set(warehouse_columns).issubset(warehouses.columns)
    ):
        raise ValueError("Required financial columns are missing")

    # 2. Primary keys
    report(
        "Order IDs are unique and not NULL",
        orders["order_id"].notna().all()
        and orders["order_id"].is_unique,
    )

    report(
        "Warehouse IDs are unique and not NULL",
        warehouses["warehouse_id"].notna().all()
        and warehouses["warehouse_id"].is_unique,
    )

    # 3. Numeric values
    order_numeric = [
        "revenue_amount",
        "shipping_cost",
        "contribution_after_shipping",
    ]

    warehouse_numeric = [
        "total_revenue",
        "warehouse_operating_cost",
        "total_shipping_cost",
        "total_cost",
        "financial_result",
    ]

    order_values_valid = (
        orders[order_numeric].notna().all().all()
        and (orders[order_numeric] >= 0).all().all()
    )

    report(
        "Order revenue and shipping costs are non-negative",
        order_values_valid,
    )

    warehouse_values_valid = (
        warehouses[warehouse_numeric].notna().all().all()
        and (
            warehouses[
                [
                    "total_revenue",
                    "warehouse_operating_cost",
                    "total_shipping_cost",
                    "total_cost",
                ]
            ] >= 0
        ).all().all()
    )

    report(
        "Warehouse revenue and costs are non-negative",
        warehouse_values_valid,
    )

    # 4. Order contribution calculation
    expected_contribution = (
        orders["revenue_amount"]
        - orders["shipping_cost"]
    )

    contribution_valid = (
        (
            orders["contribution_after_shipping"]
            - expected_contribution
        ).abs() < 0.000001
    ).all()

    report(
        "Order contribution after shipping is correct",
        contribution_valid,
    )

    # 5. Warehouse total cost
    expected_total_cost = (
        warehouses["warehouse_operating_cost"]
        + warehouses["total_shipping_cost"]
    )

    total_cost_valid = (
        (
            warehouses["total_cost"]
            - expected_total_cost
        ).abs() < 0.000001
    ).all()

    report(
        "Warehouse total cost is correct",
        total_cost_valid,
    )

    # 6. Warehouse financial result
    expected_result = (
        warehouses["total_revenue"]
        - warehouses["total_cost"]
    )

    result_valid = (
        (
            warehouses["financial_result"]
            - expected_result
        ).abs() < 0.000001
    ).all()

    report(
        "Warehouse financial result is correct",
        result_valid,
    )

    # 7. Margin ranges and calculations
    order_expected_margin = (
        orders["contribution_after_shipping"]
        / orders["revenue_amount"].replace(0, pd.NA)
        * 100
    )

    order_margin_valid = (
        (
            orders["contribution_margin_pct"].isna()
            & order_expected_margin.isna()
        )
        |
        (
            (
                orders["contribution_margin_pct"]
                - order_expected_margin
            ).abs() < 0.000001
        )
    ).all()

    report(
        "Order contribution margin is correctly calculated",
        order_margin_valid,
    )

    warehouse_expected_margin = (
        warehouses["financial_result"]
        / warehouses["total_revenue"].replace(0, pd.NA)
        * 100
    )

    warehouse_margin_valid = (
        (
            warehouses["financial_margin_pct"].isna()
            & warehouse_expected_margin.isna()
        )
        |
        (
            (
                warehouses["financial_margin_pct"]
                - warehouse_expected_margin
            ).abs() < 0.000001
        )
    ).all()

    report(
        "Warehouse financial margin is correctly calculated",
        warehouse_margin_valid,
    )

    # 8. Reconcile totals across datasets
    report(
        "Total order revenue matches warehouse revenue",
        abs(
            orders["revenue_amount"].sum()
            - warehouses["total_revenue"].sum()
        ) < 0.000001,
    )

    report(
        "Total shipping cost matches between datasets",
        abs(
            orders["shipping_cost"].sum()
            - warehouses["total_shipping_cost"].sum()
        ) < 0.000001,
    )

    # Final report
    print("\n" + "=" * 70)
    print(f"Orders checked: {len(orders)}")
    print(f"Warehouses checked: {len(warehouses)}")
    print(f"Failed checks: {failed_checks}")

    if failed_checks == 0:
        print("RESULT: ALL FINANCIAL PERFORMANCE CHECKS PASSED")
    else:
        print("RESULT: FINANCIAL PERFORMANCE VALIDATION FAILED")
        raise ValueError(
            f"{failed_checks} validation checks failed"
        )


if __name__ == "__main__":
    validate_financial_performance()
