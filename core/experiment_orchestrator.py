"""
Experiment Orchestrator - Generic outer loop for autonomous experimentation.

This module implements the meta-loop pattern:
1. Modify workload configuration or code
2. Run experiment
3. Evaluate results against baseline
4. Keep or discard based on improvement
5. Repeat

This replaces the manual workflow described in program.md with automated logic.
"""

import os
import subprocess
import csv
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime

from .evaluator import Evaluator


class ExperimentOrchestrator:
    """
    Orchestrates the experimental loop: modify → test → evaluate → keep/discard.

    Handles:
    - Git branch management
    - Experiment execution
    - Result tracking (TSV logging)
    - Automatic rollback on failure or regression
    """

    def __init__(
        self,
        config_path: str,
        results_file: str = "results.tsv",
        workload_file: str = None,
    ):
        """
        Initialize orchestrator.

        Args:
            config_path: Path to workload configuration YAML
            results_file: Path to TSV file for logging results
            workload_file: Optional path to the workload file being modified
                          (e.g., workloads/training_workload.py)
        """
        self.config_path = config_path
        self.results_file = Path(results_file)
        self.workload_file = workload_file

        # Will be set from config
        self.evaluator: Optional[Evaluator] = None
        self.baseline_metrics: Optional[Dict[str, Any]] = None

        # Experiment tracking
        self.experiment_count = 0

    def initialize(self) -> None:
        """
        Initialize the orchestrator.

        - Creates results.tsv if it doesn't exist
        - Loads evaluator from config
        """
        # Create results file with header if it doesn't exist
        if not self.results_file.exists():
            with open(self.results_file, 'w', newline='') as f:
                writer = csv.writer(f, delimiter='\t')
                writer.writerow(['commit', 'val_metric', 'memory_gb', 'status', 'description'])
            print(f"Created results file: {self.results_file}")

        # Load config to create evaluator
        from .config import load_config
        config = load_config(self.config_path)

        self.evaluator = Evaluator(
            primary_metric=config['evaluation']['primary_metric'],
            optimization=config['evaluation']['optimization'],
            secondary_metrics=config['evaluation'].get('secondary_metrics', []),
            constraints=config['evaluation'].get('constraints', {})
        )

    def run_experiment(self, description: str = "experiment") -> Dict[str, Any]:
        """
        Run a single experiment.

        Args:
            description: Short description of what this experiment tries

        Returns:
            Dictionary with experiment results including:
            - metrics: The final metrics from the workload
            - status: 'success', 'crash', or 'fail'
            - commit: Git commit hash (if in git repo)
        """
        self.experiment_count += 1
        print(f"\n{'='*80}")
        print(f"EXPERIMENT #{self.experiment_count}: {description}")
        print(f"{'='*80}\n")

        # Get current git commit
        commit_hash = self._get_git_commit()

        # Run the workload
        result = {
            'commit': commit_hash,
            'description': description,
            'status': 'unknown',
            'metrics': {}
        }

        try:
            # Execute: uv run execute.py <config>
            cmd = ['uv', 'run', 'execute.py', self.config_path]
            print(f"Running: {' '.join(cmd)}")

            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self.evaluator.constraints.get('max_runtime_seconds', 600)  # 10 min default
            )

            # Check for "FAIL" marker (from fast-fail in training)
            if "FAIL" in proc.stdout or proc.returncode != 0:
                result['status'] = 'crash'
                print(f"\nEXPERIMENT CRASHED")
                print(f"Return code: {proc.returncode}")
                if proc.stderr:
                    print(f"Error output:\n{proc.stderr[:500]}")
            else:
                result['status'] = 'success'
                # Parse metrics from output
                result['metrics'] = self._parse_metrics(proc.stdout)
                print(f"\nEXPERIMENT COMPLETED SUCCESSFULLY")
                print(self.evaluator.format_comparison(result['metrics']))

        except subprocess.TimeoutExpired:
            result['status'] = 'timeout'
            print(f"\nEXPERIMENT TIMED OUT")
        except Exception as e:
            result['status'] = 'crash'
            print(f"\nEXPERIMENT ERROR: {e}")

        return result

    def evaluate_result(
        self,
        result: Dict[str, Any],
        baseline: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Evaluate experiment result: keep, discard, or crash.

        Args:
            result: Experiment result from run_experiment()
            baseline: Optional baseline metrics to compare against

        Returns:
            Decision: 'keep', 'discard', or 'crash'
        """
        if result['status'] in ['crash', 'timeout', 'fail']:
            return 'crash'

        metrics = result['metrics']

        # If no baseline, this is the first run - always keep
        if baseline is None:
            return 'keep'

        # Compare with baseline
        if self.evaluator.is_better(metrics, baseline):
            return 'keep'
        else:
            return 'discard'

    def log_result(
        self,
        result: Dict[str, Any],
        decision: str
    ) -> None:
        """
        Log experiment result to TSV file.

        Args:
            result: Experiment result from run_experiment()
            decision: Decision from evaluate_result()
        """
        metrics = result['metrics']
        primary_metric = self.evaluator.primary_metric

        # Extract values for TSV
        val_metric = metrics.get(primary_metric, 0.0) if result['status'] == 'success' else 0.0
        memory_gb = metrics.get('memory_gb', 0.0) if result['status'] == 'success' else 0.0

        # Append to TSV
        with open(self.results_file, 'a', newline='') as f:
            writer = csv.writer(f, delimiter='\t')
            writer.writerow([
                result['commit'][:7],  # Short commit hash
                f"{val_metric:.6f}" if result['status'] == 'success' else "0.000000",
                f"{memory_gb:.1f}",
                decision,
                result['description']
            ])

        print(f"\nLogged to {self.results_file}: {decision}")

    def should_keep_commit(self, decision: str) -> bool:
        """
        Determine if git commit should be kept based on decision.

        Args:
            decision: Decision from evaluate_result()

        Returns:
            True if commit should be kept, False if it should be reverted
        """
        return decision == 'keep'

    def _get_git_commit(self) -> str:
        """Get current git commit hash."""
        try:
            result = subprocess.run(
                ['git', 'rev-parse', 'HEAD'],
                capture_output=True,
                text=True,
                check=True
            )
            return result.stdout.strip()
        except:
            return 'unknown'

    def _parse_metrics(self, output: str) -> Dict[str, Any]:
        """
        Parse metrics from experiment output.

        Looks for lines like:
            val_bpb:          0.997900
            peak_vram_mb:     45060.2

        Args:
            output: Standard output from experiment

        Returns:
            Dictionary of parsed metrics
        """
        metrics = {}

        for line in output.splitlines():
            # Look for "key: value" pattern
            if ':' in line and not line.strip().startswith('#'):
                parts = line.split(':', 1)
                if len(parts) == 2:
                    key = parts[0].strip()
                    value_str = parts[1].strip()

                    # Try to parse as number
                    try:
                        # Remove any trailing units or text
                        value_str = value_str.split()[0] if ' ' in value_str else value_str
                        if '.' in value_str:
                            metrics[key] = float(value_str)
                        else:
                            metrics[key] = int(value_str)
                    except (ValueError, IndexError):
                        # Keep as string if not a number
                        metrics[key] = value_str

        return metrics

    def run_baseline(self) -> Dict[str, Any]:
        """
        Run baseline experiment to establish starting point.

        Returns:
            Baseline metrics
        """
        print("\nRUNNING BASELINE EXPERIMENT")
        print("="*80)

        result = self.run_experiment(description="baseline")

        if result['status'] != 'success':
            raise RuntimeError("Baseline experiment failed - cannot proceed")

        # Always log baseline as 'keep'
        self.log_result(result, 'keep')

        self.baseline_metrics = result['metrics']
        return result

    def run_loop(
        self,
        max_experiments: Optional[int] = None,
        callback_modify: Optional[callable] = None
    ) -> None:
        """
        Run the autonomous experimentation loop.

        Args:
            max_experiments: Maximum number of experiments to run (None = infinite)
            callback_modify: Optional function called before each experiment to
                           modify the workload. Should return description string.
                           If not provided, loop will pause for manual modification.
        """
        if self.baseline_metrics is None:
            # Run baseline if not done yet
            self.run_baseline()

        current_best = self.baseline_metrics.copy()
        iteration = 0

        while max_experiments is None or iteration < max_experiments:
            iteration += 1

            # Modify workload (either via callback or manual)
            if callback_modify:
                description = callback_modify()
            else:
                print(f"\nIteration {iteration}: Modify workload and press Enter to continue...")
                description = input("Description: ").strip()
                if not description:
                    description = f"iteration_{iteration}"

            # Optionally commit before running
            # (This depends on your workflow - some prefer commit after success)

            # Run experiment
            result = self.run_experiment(description=description)

            # Evaluate
            decision = self.evaluate_result(result, baseline=current_best)

            # Log
            self.log_result(result, decision)

            # Update best if improved
            if decision == 'keep' and result['status'] == 'success':
                current_best = result['metrics'].copy()
                print(f"\n✓ IMPROVEMENT! New best: {current_best[self.evaluator.primary_metric]}")
            elif decision == 'discard':
                print(f"\n✗ No improvement. Discarding.")
            else:
                print(f"\n✗ Experiment failed.")

            # Could add git reset logic here if you want automatic rollback
