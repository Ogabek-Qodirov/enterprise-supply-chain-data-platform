
import subprocess
import sys


PIPELINE_STEPS = [
    {
        "name": "Warehouse Performance",
        "commands": [
            [
                sys.executable,
                "-m",
                "src.processing.gold.gold_warehouse_performance",
            ],
            [
                sys.executable,
                "-m",
                "src.processing.gold.validate_gold_warehouse_performance",
            ],
        ],
    },
    {
        "name": "Carrier Performance",
        "commands": [
            [
                sys.executable,
                "-m",
                "src.processing.gold.gold_carrier_performance",
            ],
            [
                sys.executable,
                "-m",
                "src.processing.gold.validate_gold_carrier_performance",
            ],
        ],
    },
    {
        "name": "Order Fulfillment",
        "commands": [
            [
                sys.executable,
                "-m",
                "src.processing.gold.gold_order_fulfillment",
            ],
            [
                sys.executable,
                "-m",
                "src.processing.gold.validate_gold_order_fulfillment",
            ],
        ],
    },
    {
        "name": "Financial Performance",
        "commands": [
            [
                sys.executable,
                "-m",
                "src.processing.gold.gold_financial_performance",
            ],
            [
                sys.executable,
                "-m",
                "src.processing.gold.validate_gold_financial_performance",
            ],
        ],
    },
    {
        "name": "Inventory Performance",
        "commands": [
            [
                sys.executable,
                "-m",
                "src.processing.gold.gold_inventory_performance",
            ],
            [
                sys.executable,
                "-m",
                "src.processing.gold.validate_gold_inventory_performance",
            ],
        ],
    },
    {
        "name": "Executive Summary",
        "commands": [
            [
                sys.executable,
                "-m",
                "src.processing.gold.gold_executive_summary",
            ],
            [
                sys.executable,
                "-m",
                "src.processing.gold.validate_gold_executive_summary",
            ],
        ],
    },
]


def run_gold_pipeline():
    total_steps = len(PIPELINE_STEPS)

    print("=" * 70)
    print("GOLD PIPELINE ORCHESTRATOR")
    print("=" * 70)

    for index, step in enumerate(PIPELINE_STEPS, start=1):
        print()
        print(f"[{index}/{total_steps}] {step['name']}")
        print("-" * 70)

        for command in step["commands"]:
            print(f"Running: {' '.join(command)}")

            result = subprocess.run(
                command,
                check=False,
            )

            if result.returncode != 0:
                print()
                print("=" * 70)
                print("GOLD PIPELINE FAILED")
                print(f"Failed step: {step['name']}")
                print(f"Exit code: {result.returncode}")
                print("=" * 70)

                return result.returncode

        print(f"{step['name']} completed successfully.")

    print()
    print("=" * 70)
    print("GOLD PIPELINE COMPLETED SUCCESSFULLY")
    print(f"Total business datasets: {total_steps}")
    print("All configured transformations and validations passed.")
    print("=" * 70)

    return 0


if __name__ == "__main__":
    sys.exit(run_gold_pipeline())
