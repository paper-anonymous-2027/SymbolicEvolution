---
name: symbolic-evolution-native
description: Ablation Arm 1 (Native Agent Baseline) of SymbolicEvolution. Exposes only minimal candidate submission, optional training-set constant fitting, status, and finalize commands without domain scripts or diagnostic guidelines.
license: MIT
metadata:
  version: "0.3.2"
  ablation_arm: "native-agent"
---

# SymbolicEvolution — Native Agent Baseline (Ablation Arm 1)

> **Ablation Scope**: This variant matches the `native_agent` experimental arm. The coding agent performs analysis and symbolic hypothesis generation on its own using only the minimal public candidate submission/scoring interface below (no domain warm-start probes, no specialized symbolic search adapters, and no custom workflow or diagnostic guidelines).

## Task Specification

Find a symbolic expression predicting the target from the input variables. Task metadata is in `/input/task.json`, and the numeric samples are in `/input/train.csv` and `/input/valid.csv`. Use `/work` for working files. The submitted candidate bank is ranked by the experiment's validation rule. Register candidates through the supplied command. The experiment allows at most 30 successful model responses and 30 recorded tool batches. Result records are maintained by the evaluation commands.

## Candidate Scoring Interface

The candidate scoring interface is:

```bash
"$SR_REPLICA_PYTHON" "$SR_REPLICA_SCRIPT" COMMAND
```

where `$SR_REPLICA_SCRIPT` points to `scripts/score_client.py`.

Commands are:
- `status` — reports the submitted candidates and remaining tool budget.
- `submit FORMULA [--fit]` — evaluates a formula on train and validation, and optionally fits free parameters on train. Records one tool batch.
- `finalize` — writes the selected formula when the tool stopping condition is met. The launcher saves a recorded candidate if the model response budget expires.

*(Note: For local standalone testing without a sandboxed Unix-socket scoring daemon, `scripts/score_client.py` also supports `--direct --input <input_dir> --records <records_dir>` or starting `scripts/evaluator/score_server.py`.)*
