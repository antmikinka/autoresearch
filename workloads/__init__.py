"""
Workload implementations for the autoresearch framework.

This package contains concrete implementations of WorkloadExecutor for various domains.
"""

from .training_workload import TrainingWorkload

__all__ = ['TrainingWorkload']
