"""
Main entry point for the autoresearch framework.

Usage:
    uv run execute.py <config_file>
    uv run execute.py configs/training.yaml

This replaces the original train.py with a generic workload execution system.
"""

import sys
import importlib
from pathlib import Path

from core import load_config, Evaluator


def main():
    """Load config, instantiate workload, and execute."""
    if len(sys.argv) < 2:
        print("Usage: uv run execute.py <config_file>")
        print("Example: uv run execute.py configs/training.yaml")
        sys.exit(1)

    config_path = sys.argv[1]

    # Load configuration
    print(f"Loading configuration from: {config_path}")
    config = load_config(config_path)

    # Import workload class
    module_name = config['workload']['module']
    class_name = config['workload']['type']

    print(f"Importing workload: {class_name} from {module_name}")
    module = importlib.import_module(module_name)
    WorkloadClass = getattr(module, class_name)

    # Instantiate workload
    workload = WorkloadClass()

    # Setup and run
    print("Setting up workload...")
    workload.setup(config)

    print("Starting execution...")
    try:
        final_metrics = workload.run()
    except Exception as e:
        print(f"\nEXECUTION FAILED: {e}")
        print("FAIL")
        sys.exit(1)

    # Create evaluator to display results
    evaluator = Evaluator(
        primary_metric=config['evaluation']['primary_metric'],
        optimization=config['evaluation']['optimization'],
        secondary_metrics=config['evaluation'].get('secondary_metrics', [])
    )

    print("\nFinal Results:")
    print(evaluator.format_comparison(final_metrics))

    return 0


if __name__ == "__main__":
    sys.exit(main())
