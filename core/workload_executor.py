"""
Abstract base class for workload executors.

A WorkloadExecutor defines how to run, monitor, and evaluate any iterative workload.
This abstraction enables the autoresearch framework to work with ANY domain:
- Neural network training
- Algorithm optimization
- System benchmarking
- API design iteration
- Code refactoring
- And more...
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import time


class WorkloadExecutor(ABC):
    """
    Abstract base class for workload execution.

    Subclasses implement domain-specific workloads by providing:
    1. Setup logic (initialization, resource allocation)
    2. Execution steps (the actual work to be done)
    3. Termination conditions (time budget, convergence, etc.)
    4. Finalization (cleanup, final metrics)
    """

    def __init__(self):
        self.config: Optional[Dict[str, Any]] = None
        self.start_time: Optional[float] = None
        self.time_budget: Optional[float] = None
        self.step_count: int = 0

    @abstractmethod
    def setup(self, config: Dict[str, Any]) -> None:
        """
        Initialize the workload with configuration.

        Args:
            config: Dictionary containing all workload parameters.
                    Must include 'execution.time_budget' if using time-based termination.

        This method should:
        - Store necessary config
        - Initialize resources (models, data, connections, etc.)
        - Set up any required state
        """
        self.config = config
        self.time_budget = config.get('execution', {}).get('time_budget')
        self.start_time = None

    @abstractmethod
    def execute_step(self) -> Dict[str, Any]:
        """
        Execute one iteration of the workload.

        Returns:
            Dictionary of metrics from this step. Should include at minimum
            the primary metric being optimized (e.g., 'loss', 'accuracy', 'latency').

        This method should:
        - Perform one unit of work
        - Collect and return metrics
        - Handle errors gracefully
        """
        pass

    @abstractmethod
    def should_continue(self) -> bool:
        """
        Check whether workload execution should continue.

        Returns:
            True if workload should continue, False if it should terminate.

        Common termination conditions:
        - Time budget exceeded
        - Convergence achieved
        - Error threshold crossed
        - Maximum iterations reached
        """
        pass

    @abstractmethod
    def finalize(self) -> Dict[str, Any]:
        """
        Clean up resources and return final metrics.

        Returns:
            Dictionary of final metrics to be logged and evaluated.
            Must include the primary metric specified in config.

        This method should:
        - Perform final evaluation
        - Clean up resources
        - Return comprehensive metrics
        """
        pass

    def run(self) -> Dict[str, Any]:
        """
        Main execution loop. Runs setup → execute → finalize workflow.

        Returns:
            Final metrics from the workload execution.

        This is the standard execution pattern. Override only if you need
        fundamentally different control flow.
        """
        if self.config is None:
            raise RuntimeError("Must call setup() before run()")

        self.start_time = time.time()
        self.step_count = 0

        # Main execution loop
        while self.should_continue():
            step_metrics = self.execute_step()
            self.step_count += 1

        # Finalize and return results
        final_metrics = self.finalize()
        return final_metrics

    def get_elapsed_time(self) -> float:
        """Get elapsed time since start of execution."""
        if self.start_time is None:
            return 0.0
        return time.time() - self.start_time

    def is_time_budget_exceeded(self) -> bool:
        """Check if time budget has been exceeded."""
        if self.time_budget is None:
            return False
        return self.get_elapsed_time() >= self.time_budget
