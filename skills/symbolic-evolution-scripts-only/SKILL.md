---
name: symbolic-evolution-scripts-only
description: Ablation Arm 2 (Scripts Only) of SymbolicEvolution. Provides the unified 9-tool adapter, warm-start probes, and candidate ledger without custom 5-step workflow or structural diagnostic guidelines.
license: MIT
metadata:
  version: "0.3.2"
  ablation_arm: "scripts-only"
---

# SymbolicEvolution — Scripts Only (Ablation Arm 2)

> **Ablation Scope**: This variant matches the `scripts_only` experimental arm. It retains the unified tool interface (`scripts/replica.py`), automatic opening (`open`), training-only warm-start probes (`probe`), candidate ledger feedback, and the upstream `discover-symbolic-laws` opening skill, while removing our custom 5-step search workflow and structural/dynamics diagnostic rules.

## Task Specification

Find a symbolic expression predicting the target from the input variables. Task metadata is in `/input/task.json`, and the numeric samples are in `/input/train.csv` and `/input/valid.csv`. Use `/work` for working files. The submitted candidate bank is ranked by the experiment's validation rule. Register candidates through the supplied command. The experiment allows at most 30 successful model responses and 30 recorded tool batches. Result records are maintained by the evaluation commands.

## Tool Interface

The tool interface is:

```bash
"$SR_REPLICA_PYTHON" "$SR_REPLICA_SCRIPT" \
  --input "$SR_REPLICA_INPUT" \
  --records "$SR_REPLICA_RECORDS" \
  COMMAND
```

- Use `schema [NAME ...]` for tool names and argument schemas.
- Use `step -` to read one JSON request from stdin, or `step FILE` to read a request file. A request has a sequential integer `round`, non-empty `hypothesis` text, and a `calls` array. Each call has a `name` and a `params` object.
- `open [--objective mse|scaled_mse|precision_mse]` initializes the run with opening diagnostics (`statistics_analysis`, `relationship_analysis`, `read_skill`).
- `probe` runs bounded training-only warm-start candidate screening once at opening in normalized selection modes.
- `status` reports the current state, candidate frontier, and next round.
- `finalize` writes the selected formula when the tool stopping condition is met. The launcher saves a recorded candidate if the model response budget expires.
