# Autoresearch - Generic Iterative Improvement Framework

**A framework for autonomous experimentation across any domain.**

Autoresearch started as a system for autonomous neural network training experiments. We've now abstracted the core loop into a **generic iterative improvement framework** that works for ANY domain requiring systematic experimentation:

- Algorithm optimization
- System performance tuning
- Configuration search
- API design iteration
- Code refactoring
- And much more...

## Core Concept

The framework implements a two-level loop pattern:

**Inner Loop (Workload Execution)**:
```
Setup → Execute → Monitor → Finalize → Return Metrics
```

**Outer Loop (Experimentation)**:
```
Modify → Test → Evaluate → Keep/Discard → Repeat
```

This pattern is universal. Whether you're training neural networks, optimizing sorting algorithms, or tuning database queries, the workflow is the same.

## Quick Start

### 1. Install

```bash
# Install uv if you don't have it
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
uv sync
```

### 2. Run an Example

```bash
# Neural network training (original use case)
uv run execute.py configs/training.yaml

# Algorithm optimization
uv run execute.py configs/algorithm_optimization.yaml
```

### 3. Create Your Own Workload

1. **Copy the template**:
   ```bash
   cp configs/template.yaml configs/my_workload.yaml
   ```

2. **Create a workload class** in `workloads/my_workload.py`:
   ```python
   from core import WorkloadExecutor

   class MyWorkload(WorkloadExecutor):
       def setup(self, config):
           # Initialize your workload
           pass

       def execute_step(self):
           # Do one unit of work
           return {'metric': value}

       def should_continue(self):
           # Check if work is done
           return not self.is_time_budget_exceeded()

       def finalize(self):
           # Return final metrics
           return {'primary_metric': final_value}
   ```

3. **Update the config** to point to your workload

4. **Run it**:
   ```bash
   uv run execute.py configs/my_workload.yaml
   ```

## Architecture

### Core Components

**`core/workload_executor.py`** - Abstract base class for all workloads
**`core/evaluator.py`** - Metric comparison and evaluation logic
**`core/config.py`** - YAML configuration loading and validation
**`core/experiment_orchestrator.py`** - Outer loop automation

### Workload Implementations

**`workloads/training_workload.py`** - Neural network training (original)
**`workloads/examples/algorithm_optimization.py`** - Sorting algorithm benchmarks
**`workloads/examples/`** - More examples...

### Entry Points

**`execute.py`** - Run a single workload experiment
**`program.md`** - Agent instructions for autonomous experimentation

## Configuration

All workloads are configured via YAML files in `configs/`:

```yaml
workload:
  type: "YourWorkloadClass"
  module: "workloads.your_module"

execution:
  time_budget: 300  # seconds
  device: "cuda"

evaluation:
  primary_metric: "your_metric"
  optimization: "minimize"  # or "maximize"
  secondary_metrics: ["metric2", "metric3"]

workload_params:
  # Your custom parameters here
  param1: value1
```

## Use Cases

### 1. Neural Network Training (Original)

Autonomously experiments with model architectures, optimizers, and hyperparameters to minimize validation loss.

See: `configs/training.yaml`, `workloads/training_workload.py`

### 2. Algorithm Optimization

Benchmarks and optimizes algorithm implementations, measuring performance metrics like execution time and comparison counts.

See: `configs/algorithm_optimization.yaml`, `workloads/examples/algorithm_optimization.py`

### 3. Your Domain

The framework is designed to be extended. Any iterative improvement task can be expressed as a `WorkloadExecutor`.

## Autonomous Experimentation

The framework integrates with AI agents (like Claude) for fully autonomous research:

1. Agent reads `program.md` instructions
2. Agent modifies workload code or configuration
3. Agent runs experiment via `execute.py`
4. Agent evaluates results
5. Agent keeps improvements, discards regressions
6. Repeat indefinitely

This enables overnight autonomous research where you wake up to a log of experiments and improvements.

## Design Principles

- **Single abstraction**: All workloads inherit from `WorkloadExecutor`
- **Configuration over code**: YAML configs for parameters
- **Pluggable evaluation**: Define your own metrics and optimization direction
- **Time-boxed**: Fixed time budgets ensure fair comparisons
- **Git-integrated**: Designed to work with version control for tracking experiments

## Original Context

This framework was abstracted from an autonomous neural network training system. The original README explains the training-specific context:

- Fixed 5-minute training runs for fair comparison
- Single-GPU GPT implementation
- Muon optimizer + AdamW
- BPE tokenization on FineWeb-Edu

The training workload is preserved as `workloads/training_workload.py` and still works exactly as before.

## Creating New Workloads

To add a new workload type:

1. Create a Python file in `workloads/` or `workloads/examples/`
2. Subclass `WorkloadExecutor` and implement the four methods:
   - `setup(config)` - Initialize from configuration
   - `execute_step()` - Run one iteration, return metrics
   - `should_continue()` - Check termination condition
   - `finalize()` - Cleanup and return final metrics
3. Create a YAML config in `configs/`
4. Run with `uv run execute.py configs/your_config.yaml`

See `configs/template.yaml` and example workloads for guidance.

## License

MIT
