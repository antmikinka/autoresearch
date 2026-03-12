"""
Algorithm Optimization Workload Example

This demonstrates using the autoresearch framework for optimizing algorithm implementations.
The workload tests different sorting algorithm implementations and measures performance.
"""

import time
import random
from typing import Dict, Any
import math

from core import WorkloadExecutor


class AlgorithmOptimizationWorkload(WorkloadExecutor):
    """
    Example workload for optimizing sorting algorithms.

    This shows how to adapt the framework for non-ML use cases.
    You could modify the sorting implementation and let the framework
    find the best performing variant.
    """

    def setup(self, config: Dict[str, Any]) -> None:
        """Initialize the sorting benchmark."""
        super().setup(config)

        params = config.get('workload_params', {})

        # Benchmark parameters
        self.array_size = params.get('array_size', 10000)
        self.num_trials = params.get('num_trials', 100)
        self.sort_implementation = params.get('sort_implementation', 'quicksort')

        # Generate test data
        random.seed(42)
        self.test_arrays = [
            [random.randint(0, 100000) for _ in range(self.array_size)]
            for _ in range(self.num_trials)
        ]

        # Metrics tracking
        self.total_comparisons = 0
        self.total_time = 0.0
        self.trials_completed = 0

        print(f"Benchmarking {self.sort_implementation} on arrays of size {self.array_size}")
        print(f"Running {self.num_trials} trials")

    def execute_step(self) -> Dict[str, Any]:
        """Run one sorting trial."""
        if self.trials_completed >= len(self.test_arrays):
            return {'done': True}

        # Get test array
        arr = self.test_arrays[self.trials_completed].copy()

        # Time the sort
        start = time.perf_counter()
        comparisons = self._sort(arr)
        elapsed = time.perf_counter() - start

        # Verify correctness
        is_sorted = all(arr[i] <= arr[i+1] for i in range(len(arr)-1))
        if not is_sorted:
            raise RuntimeError("Sort produced incorrect result!")

        self.total_comparisons += comparisons
        self.total_time += elapsed
        self.trials_completed += 1

        if self.trials_completed % 10 == 0:
            avg_time = self.total_time / self.trials_completed * 1000
            print(f"\rProgress: {self.trials_completed}/{self.num_trials} | "
                  f"Avg time: {avg_time:.2f}ms", end="", flush=True)

        return {
            'trial': self.trials_completed,
            'time_ms': elapsed * 1000,
            'comparisons': comparisons,
        }

    def should_continue(self) -> bool:
        """Continue until all trials are done or time budget exceeded."""
        if self.is_time_budget_exceeded():
            return False
        return self.trials_completed < len(self.test_arrays)

    def finalize(self) -> Dict[str, Any]:
        """Compute final performance metrics."""
        print("\n")

        if self.trials_completed == 0:
            raise RuntimeError("No trials completed")

        avg_time_ms = (self.total_time / self.trials_completed) * 1000
        avg_comparisons = self.total_comparisons / self.trials_completed

        print("---")
        print(f"avg_time_ms:      {avg_time_ms:.4f}")
        print(f"avg_comparisons:  {avg_comparisons:.0f}")
        print(f"trials_completed: {self.trials_completed}")

        return {
            'avg_time_ms': avg_time_ms,
            'avg_comparisons': avg_comparisons,
            'trials_completed': self.trials_completed,
            'memory_gb': 0.1,  # Minimal memory for this workload
        }

    def _sort(self, arr):
        """
        Sort implementation - THIS IS WHAT YOU'D MODIFY IN EXPERIMENTS.

        Returns number of comparisons performed.
        """
        if self.sort_implementation == 'quicksort':
            return self._quicksort(arr, 0, len(arr) - 1)
        elif self.sort_implementation == 'mergesort':
            return self._mergesort(arr, 0, len(arr) - 1)
        elif self.sort_implementation == 'heapsort':
            return self._heapsort(arr)
        else:
            # Fallback to Python's built-in (Timsort)
            arr.sort()
            return len(arr) * int(math.log2(len(arr) + 1))  # Approximate

    def _quicksort(self, arr, low, high):
        """Quicksort with comparison counting."""
        comparisons = 0

        def partition(low, high):
            nonlocal comparisons
            pivot = arr[high]
            i = low - 1
            for j in range(low, high):
                comparisons += 1
                if arr[j] <= pivot:
                    i += 1
                    arr[i], arr[j] = arr[j], arr[i]
            arr[i + 1], arr[high] = arr[high], arr[i + 1]
            return i + 1

        def quicksort_helper(low, high):
            nonlocal comparisons
            if low < high:
                pi = partition(low, high)
                quicksort_helper(low, pi - 1)
                quicksort_helper(pi + 1, high)

        if low < high:
            quicksort_helper(low, high)

        return comparisons

    def _mergesort(self, arr, left, right):
        """Mergesort with comparison counting."""
        comparisons = 0

        def merge(left, mid, right):
            nonlocal comparisons
            left_arr = arr[left:mid+1]
            right_arr = arr[mid+1:right+1]

            i = j = 0
            k = left

            while i < len(left_arr) and j < len(right_arr):
                comparisons += 1
                if left_arr[i] <= right_arr[j]:
                    arr[k] = left_arr[i]
                    i += 1
                else:
                    arr[k] = right_arr[j]
                    j += 1
                k += 1

            while i < len(left_arr):
                arr[k] = left_arr[i]
                i += 1
                k += 1

            while j < len(right_arr):
                arr[k] = right_arr[j]
                j += 1
                k += 1

        def mergesort_helper(left, right):
            nonlocal comparisons
            if left < right:
                mid = (left + right) // 2
                mergesort_helper(left, mid)
                mergesort_helper(mid + 1, right)
                merge(left, mid, right)

        if left < right:
            mergesort_helper(left, right)

        return comparisons

    def _heapsort(self, arr):
        """Heapsort with comparison counting."""
        comparisons = 0
        n = len(arr)

        def heapify(n, i):
            nonlocal comparisons
            largest = i
            left = 2 * i + 1
            right = 2 * i + 2

            if left < n:
                comparisons += 1
                if arr[left] > arr[largest]:
                    largest = left

            if right < n:
                comparisons += 1
                if arr[right] > arr[largest]:
                    largest = right

            if largest != i:
                arr[i], arr[largest] = arr[largest], arr[i]
                heapify(n, largest)

        # Build heap
        for i in range(n // 2 - 1, -1, -1):
            heapify(n, i)

        # Extract elements
        for i in range(n - 1, 0, -1):
            arr[0], arr[i] = arr[i], arr[0]
            heapify(i, 0)

        return comparisons
