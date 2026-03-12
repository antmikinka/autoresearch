"""
Autoresearch Core Framework

Generic iterative improvement framework abstracted from neural network training.
Enables autonomous experimentation across any domain through a unified interface.
"""

from .workload_executor import WorkloadExecutor
from .evaluator import Evaluator
from .config import ConfigLoader, load_config
from .experiment_orchestrator import ExperimentOrchestrator

__all__ = [
    'WorkloadExecutor',
    'Evaluator',
    'ConfigLoader',
    'load_config',
    'ExperimentOrchestrator',
]
