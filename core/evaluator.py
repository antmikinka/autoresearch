"""
Metric evaluation and comparison logic.

The Evaluator determines whether new experimental results are better than baseline,
supporting different optimization directions and multi-objective evaluation.
"""

from typing import Dict, Any, Optional, List
import math


class Evaluator:
    """
    Evaluates and compares experimental results based on metrics.

    Supports:
    - Minimize or maximize primary metric
    - Multi-objective evaluation with secondary metrics
    - Soft constraints (e.g., memory budget)
    """

    def __init__(
        self,
        primary_metric: str,
        optimization: str = "minimize",
        secondary_metrics: Optional[List[str]] = None,
        constraints: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize evaluator.

        Args:
            primary_metric: Name of the primary metric to optimize
            optimization: Either "minimize" or "maximize"
            secondary_metrics: Optional list of additional metrics to track
            constraints: Optional dict of constraint names to threshold values
                        e.g., {"memory_gb": 50.0} means memory must be <= 50GB
        """
        if optimization not in ["minimize", "maximize"]:
            raise ValueError(f"optimization must be 'minimize' or 'maximize', got '{optimization}'")

        self.primary_metric = primary_metric
        self.optimization = optimization
        self.secondary_metrics = secondary_metrics or []
        self.constraints = constraints or {}

    def is_better(
        self,
        new_metrics: Dict[str, Any],
        baseline_metrics: Dict[str, Any],
        tolerance: float = 0.0
    ) -> bool:
        """
        Determine if new metrics are better than baseline.

        Args:
            new_metrics: Metrics from new experiment
            baseline_metrics: Metrics from baseline/previous best
            tolerance: Minimum improvement required (absolute or relative)
                      e.g., 0.001 requires at least 0.001 improvement

        Returns:
            True if new metrics are better than baseline, False otherwise
        """
        # Check constraints first - if violated, immediately reject
        if not self._satisfies_constraints(new_metrics):
            return False

        # Extract primary metric values
        new_value = new_metrics.get(self.primary_metric)
        baseline_value = baseline_metrics.get(self.primary_metric)

        # Handle missing metrics
        if new_value is None:
            return False
        if baseline_value is None:
            return True  # First valid result is always accepted

        # Handle NaN or infinite values
        if not math.isfinite(new_value):
            return False
        if not math.isfinite(baseline_value):
            return True

        # Compare based on optimization direction
        if self.optimization == "minimize":
            improvement = baseline_value - new_value
        else:  # maximize
            improvement = new_value - baseline_value

        # Check if improvement exceeds tolerance
        return improvement > tolerance

    def _satisfies_constraints(self, metrics: Dict[str, Any]) -> bool:
        """
        Check if metrics satisfy all constraints.

        Args:
            metrics: Metrics to check

        Returns:
            True if all constraints are satisfied, False otherwise
        """
        for constraint_name, threshold in self.constraints.items():
            value = metrics.get(constraint_name)
            if value is None:
                continue  # Skip if metric not present

            # Constraints are always "less than or equal" (e.g., memory <= threshold)
            if value > threshold:
                return False

        return True

    def format_comparison(
        self,
        new_metrics: Dict[str, Any],
        baseline_metrics: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Format a human-readable comparison of metrics.

        Args:
            new_metrics: New experimental metrics
            baseline_metrics: Optional baseline metrics for comparison

        Returns:
            Formatted string showing metrics and changes
        """
        lines = []

        # Primary metric
        new_val = new_metrics.get(self.primary_metric, "N/A")
        lines.append(f"{self.primary_metric}: {new_val}")

        if baseline_metrics:
            baseline_val = baseline_metrics.get(self.primary_metric)
            if baseline_val is not None and isinstance(new_val, (int, float)):
                delta = new_val - baseline_val
                if self.optimization == "minimize":
                    symbol = "↓" if delta < 0 else "↑"
                else:
                    symbol = "↑" if delta > 0 else "↓"
                pct = abs(delta / baseline_val * 100) if baseline_val != 0 else 0
                lines.append(f"  {symbol} {abs(delta):.6f} ({pct:.2f}% change)")

        # Secondary metrics
        if self.secondary_metrics:
            lines.append("\nSecondary metrics:")
            for metric in self.secondary_metrics:
                val = new_metrics.get(metric, "N/A")
                lines.append(f"  {metric}: {val}")

        return "\n".join(lines)

    def extract_key_metrics(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract only the metrics relevant for evaluation.

        Args:
            metrics: Full metrics dictionary

        Returns:
            Dictionary containing only primary and secondary metrics
        """
        key_metrics = {}

        if self.primary_metric in metrics:
            key_metrics[self.primary_metric] = metrics[self.primary_metric]

        for metric in self.secondary_metrics:
            if metric in metrics:
                key_metrics[metric] = metrics[metric]

        for constraint in self.constraints:
            if constraint in metrics:
                key_metrics[constraint] = metrics[constraint]

        return key_metrics
