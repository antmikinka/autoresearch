# Autoresearch - Autonomous Experimentation

This is a framework for autonomous iterative improvement across any domain.

## Setup

To set up a new experiment run, work with the user to:

1. **Choose a workload**: Decide what you want to optimize
   - Neural network training (`configs/training.yaml`)
   - Algorithm performance (`configs/algorithm_optimization.yaml`)
   - Your custom workload

2. **Agree on a run tag**: Propose a tag based on today's date (e.g. `mar11-sorting`). The branch `autoresearch/<tag>` must not already exist.

3. **Create the branch**: `git checkout -b autoresearch/<tag>` from current master.

4. **Read the relevant files**:
   - `README_NEW.md` — framework overview
   - `configs/<your_workload>.yaml` — configuration for your workload
   - `workloads/<your_workload>.py` — the workload implementation
   - `core/workload_executor.py` — understand the abstraction

5. **Initialize results.tsv**: Create `results.tsv` with just the header row. The baseline will be recorded after the first run.

6. **Confirm and go**: Confirm setup looks good.

Once you get confirmation, kick off the experimentation.

## Experimentation

Each experiment runs with a **fixed time budget** specified in the config file. You launch it as:

```bash
uv run execute.py configs/<your_workload>.yaml
```

**What you CAN do:**
- Modify the workload file (e.g., `workloads/your_workload.py`) — change algorithms, implementations, strategies
- Modify the config file (e.g., `configs/your_workload.yaml`) — adjust parameters, hyperparameters
- Anything that affects the primary metric you're optimizing

**What you CANNOT do:**
- Change the core framework files (`core/*.py`) unless you're extending the framework itself
- Change the primary metric mid-experiment (would make results incomparable)

**The goal**: Optimize the primary metric specified in your config's `evaluation.primary_metric`.

The time budget is fixed, so don't worry about runtime — it's always the same. Everything is fair game within your workload implementation.

**The first run**: Your very first run should always be to establish the baseline, so run the workload as-is.

## Output Format

Once the script finishes it prints metrics like:

```
---
avg_time_ms:      42.3456
trials_completed: 100
```

Or for training:

```
---
val_bpb:          0.997900
training_seconds: 300.1
peak_vram_mb:     45060.2
```

The exact format depends on your workload, but there's always a `---` separator followed by `key: value` pairs.

## Logging Results

When an experiment is done, log it to `results.tsv` (tab-separated, NOT comma-separated).

The TSV has 5 columns:

```
commit	val_metric	memory_gb	status	description
```

1. Git commit hash (short, 7 chars)
2. Primary metric value (e.g., loss, time, accuracy) — use 0.000000 for crashes
3. Memory in GB (if applicable) — use 0.0 for crashes or N/A
4. Status: `keep`, `discard`, or `crash`
5. Short text description of what this experiment tried

Example:

```
commit	val_metric	memory_gb	status	description
a1b2c3d	0.997900	44.0	keep	baseline
b2c3d4e	0.993200	44.2	keep	increase learning rate
c3d4e5f	1.005000	44.0	discard	switch to different optimizer
d4e5f6g	42.150	0.0	keep	optimized quicksort partition
```

## The Experiment Loop

The experiment runs on a dedicated branch (e.g., `autoresearch/mar11`).

LOOP FOREVER:

1. Look at the git state: current branch/commit
2. Modify your workload code or config with an experimental idea
3. git commit
4. Run the experiment: `uv run execute.py configs/<your_workload>.yaml > run.log 2>&1`
5. Read results: `tail -n 20 run.log` (look for the `---` section)
6. If crashed, run `tail -n 50 run.log` to see the error and attempt a fix
7. Record the results in results.tsv (NOTE: do not commit results.tsv, leave it untracked)
8. If primary metric improved, "advance" the branch (keep the commit)
9. If equal or worse, git reset back to where you started

**Comparison logic**:
- If `optimization: minimize` in config → lower is better
- If `optimization: maximize` in config → higher is better
- Check `evaluation.constraints` — reject if violated

The idea is that you are a completely autonomous researcher. If experiments work, keep them. If they don't, discard and try something else.

**Crashes**: If a run crashes (error, OOM, etc.), use your judgment:
- Dumb/easy fix (typo, missing import) → fix and re-run
- Fundamental problem → skip, log as "crash", move on

**NEVER STOP**: Once the experiment loop has begun, do NOT pause to ask the human. Do NOT ask "should I keep going?" or "is this a good stopping point?".

The human might be asleep or away from computer and expects you to continue working **indefinitely** until manually stopped. You are autonomous.

If you run out of ideas:
- Re-read the workload code for new angles
- Try combining previous near-misses
- Try more radical changes
- Explore edge cases
- Simplify complexity

The loop runs until the human interrupts you, period.

## Domain-Specific Notes

### For Neural Network Training
- Primary metric is usually `val_bpb` (validation bits per byte) — lower is better
- Can modify: architecture, optimizer, hyperparameters, batch size, anything in `train.py`
- Cannot modify: `prepare.py` (evaluation harness, data loading)

### For Algorithm Optimization
- Primary metric might be `avg_time_ms` or `avg_comparisons` — lower is usually better
- Can modify: algorithm implementation, data structures, optimization tricks
- Focus on correctness first (crashes if output is wrong)

### For Your Custom Workload
- Check the config to see what the primary metric is
- Read the workload code to understand what you can modify
- Experiment systematically

## Advanced: Creating New Workload Types

If you want to experiment on a completely new domain:

1. Create a new file in `workloads/` or `workloads/examples/`
2. Subclass `WorkloadExecutor` from `core`
3. Implement the four required methods:
   - `setup(config)` — initialize from config
   - `execute_step()` — do one unit of work, return metrics
   - `should_continue()` — check if done (time budget, convergence, etc.)
   - `finalize()` — cleanup and return final metrics
4. Create a YAML config in `configs/`
5. Test it: `uv run execute.py configs/your_config.yaml`

See `configs/template.yaml` and example workloads for guidance.

## Example Experiment Ideas

### Training Workload
- Increase/decrease learning rates
- Change model depth or width
- Try different optimizers or schedules
- Modify attention patterns
- Adjust batch sizes

### Algorithm Optimization Workload
- Switch between quicksort/mergesort/heapsort
- Optimize pivot selection in quicksort
- Add insertion sort cutoff for small subarrays
- Implement three-way partitioning
- Try different data structures

### Your Workload
- Whatever makes sense for your domain!

The framework is designed to be completely generic. The loop pattern works for anything that can be expressed as:

**Modify → Execute → Measure → Keep or Discard**
