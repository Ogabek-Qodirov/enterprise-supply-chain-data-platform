import subprocess
import sys
from pathlib import Path
from datetime import datetime


PROJECT_ROOT = Path(__file__).resolve().parent

INGESTION_MODULES = [
    "extract_customers",
    "extract_products",
    "extract_orders",
    "extract_order_items",
    "extract_warehouses",
    "extract_employees",
    "extract_inventory",
    "extract_warehouse_events",
    "extract_carriers",
    "extract_shipments",
    "extract_delivery_events",
    "extract_order_revenue",
    "extract_warehouse_expenses",
    "extract_shipping_costs",
]

SILVER_MODULES = [
    "transform_customers",
    "transform_products",
    "transform_orders",
    "transform_order_items",
    "transform_warehouses",
    "transform_employees",
    "transform_inventory",
    "transform_warehouse_events",
    "transform_carriers",
    "transform_shipments",
    "transform_delivery_events",
    "transform_order_revenue",
    "transform_warehouse_expenses",
    "transform_shipping_costs",
]


def run_command(name, command):
    print()
    print("=" * 70)
    print(f"RUNNING: {name}")
    print("=" * 70)

    result = subprocess.run(
        command,
        cwd=PROJECT_ROOT,
        check=False,
    )

    if result.returncode != 0:
        print()
        print("=" * 70)
        print(f"PIPELINE FAILED: {name}")
        print(f"Exit code: {result.returncode}")
        print("=" * 70)

        return False

    print(f"\nSUCCESS: {name}")
    return True


def run_pipeline():
    start_time = datetime.now()

    print("=" * 70)
    print("ENTERPRISE SUPPLY CHAIN DATA PLATFORM")
    print("FULL DATA PIPELINE")
    print("=" * 70)
    print(f"Started at: {start_time}")

    # PHASE 1: BRONZE INGESTION
    print("\n\nPHASE 1: BRONZE DATA INGESTION")

    for module in INGESTION_MODULES:
        command = [
            sys.executable,
            "-m",
            f"src.ingestion.{module}",
        ]

        if not run_command(module, command):
            return 1

    # PHASE 2: BRONZE DATA QUALITY
    print("\n\nPHASE 2: BRONZE DATA QUALITY")

    if not run_command(
        "Bronze Data Quality",
        [
            sys.executable,
            "-m",
            "src.processing.data_quality",
        ],
    ):
        return 1

    # PHASE 3: SILVER TRANSFORMATION
    print("\n\nPHASE 3: SILVER TRANSFORMATION")

    for module in SILVER_MODULES:
        command = [
            sys.executable,
            "-m",
            f"src.processing.{module}",
        ]

        if not run_command(module, command):
            return 1

    # PHASE 4: SILVER VALIDATION
    print("\n\nPHASE 4: SILVER DATA VALIDATION")

    if not run_command(
        "Silver Validation",
        [
            sys.executable,
            "-m",
            "src.processing.validate_silver",
        ],
    ):
        return 1

    # PHASE 5: GOLD PIPELINE
    print("\n\nPHASE 5: GOLD TRANSFORMATION AND VALIDATION")

    if not run_command(
        "Gold Pipeline",
        [
            sys.executable,
            "-m",
            "src.processing.gold.run_gold_pipeline",
        ],
    ):
        return 1

    # FINAL REPORT
    end_time = datetime.now()
    duration = end_time - start_time

    print()
    print("=" * 70)
    print("FULL DATA PIPELINE COMPLETED SUCCESSFULLY")
    print("=" * 70)
    print(f"Started at:  {start_time}")
    print(f"Finished at: {end_time}")
    print(f"Duration:    {duration}")
    print()
    print("BRONZE: SUCCESS")
    print("DATA QUALITY: SUCCESS")
    print("SILVER: SUCCESS")
    print("SILVER VALIDATION: SUCCESS")
    print("GOLD: SUCCESS")
    print("=" * 70)

    return 0


if __name__ == "__main__":
    sys.exit(run_pipeline())
