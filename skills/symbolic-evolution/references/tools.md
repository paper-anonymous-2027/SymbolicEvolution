# Tool Interface (`scripts/replica.py`)

The runtime environment sets `SR_REPLICA_PYTHON`, `SR_REPLICA_SCRIPT`, `SR_REPLICA_INPUT`, and `SR_REPLICA_RECORDS`. Invoke commands with:

```bash
"$SR_REPLICA_PYTHON" "$SR_REPLICA_SCRIPT" \
  --input "$SR_REPLICA_INPUT" \
  --records "$SR_REPLICA_RECORDS" \
  COMMAND
```

## Commands

- `open`: Records the opening feedback from `statistics_analysis`, `relationship_analysis`, and `read_skill` (`discover-symbolic-laws`).
- `open --objective scaled_mse`: Ranks candidates on the full validation split using `mean(((prediction - y) / (s + abs(y))) ** 2)`, where `s` is the median of non-zero `|y|` on the training split (`s = 1` for an all-zero constant target).
- `open --objective precision_mse`: Designed for observations originally stored in `float32`. If both the leading expression and a scored shorter expression satisfy train and validation error `<= (2 * eps_float32) ** 2`, and differ only by additive terms carrying near-zero fitted parameters, the shorter form is selected.
- `probe`: Executed once at opening in normalized selection modes (`scaled_mse` / `precision_mse`). Deterministically subsamples at most 768 training rows and screens up to 8 variables across square differences, signed powers, quadratic root branches, periodic differences, constant-shifted reciprocals, product powers, linear balances, and inverse hyperbolic relations. Up to 6 proposals are evaluated via native tools and logged as one tool batch.
  - When variable descriptions indicate time, state, and rate/derivative/acceleration, `probe` also screens state-dependent additive terms, state interactions, and exponentially time-modulated rate laws on training data, allocating up to 3 of the 6 slots to dynamics proposals in the same unified candidate pool.
- `schema [NAME ...]`: Lists native parameter schemas for all 9 tools (`statistics_analysis`, `relationship_analysis`, `read_skill`, `evaluate_formula`, `submit_formula`, `constant_fit`, `call_pysr`, `call_sindy`, `code_executor`), or for specified tool names.
- `step -` / `step request.json`: Reads one round JSON request from stdin (`step -`) or a saved file (`step request.json`), executes each requested tool call, records arguments/results/candidates, and prints observations plus the updated Pareto frontier.
- `status`: Prints completed round count, `next_round`, Pareto frontier, and termination state.
- `finalize`: Locks the final ranking and writes full-precision provenance into `result.json` once a native stopping condition is satisfied.

## Request Format

Submit one round at a time with sequential integer `round`, non-empty evidence-grounded `hypothesis`, and `calls` list of `{"name": "<tool>", "params": {...}}`:

```bash
printf '%s\n' '{"round": 2, "hypothesis": "...", "calls": [{"name": "evaluate_formula", "params": {"f": "...", "fit": true}}]}' \
  | "$SR_REPLICA_PYTHON" "$SR_REPLICA_SCRIPT" \
      --input "$SR_REPLICA_INPUT" --records "$SR_REPLICA_RECORDS" step -
```

Round records are committed only after all calls in the batch return. Register directly evaluable formulas in their own round before launching slower searches (PySR / SINDy), and allow a single wait window long enough for the search call to complete.

## Diagnostic Scripts (`code_executor`)

Pass inline Python via `params.program` or point `params.program_file` to a `.py` file inside the current working directory. The program reads a JSON mapping `{variable_name: values}` from stdin and prints diagnostic observations. Both the script body and its SHA256 digest are logged. Use concise diagnostics (e.g., `timeout_seconds: 25`) and expand candidate feature sets incrementally. Refer to `schema` for exact native tool parameters.

## Recorded Artifacts

- `opening.json`: Opening tool feedback, objective mode, and training target scale.
- `opening-probe.json`: Bounded training-only warm-start proposals (when `probe` is run).
- `rounds/01.json`, `rounds/02.json`, ...: Per-round hypotheses, tool calls, full-precision formulas, and RNG checkpoints.
- `result.json`: Final locked selection preserving both the displayed formula string and `full_precision_formula`.
