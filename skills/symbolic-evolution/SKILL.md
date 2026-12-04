---
name: symbolic-evolution
description: Discover symbolic regression expressions from training and validation data by combining target transformations, structural diagnostics, bounded warm-start probes, and unified native fitting/scoring tools.
license: MIT
metadata:
  version: "0.3.2"
  ablation_arm: "full-skill"
---

# SymbolicEvolution: Structure-Guided Symbolic Search (Full Skill v0.3.2)

Read the current task's `task.json`. Invoke `scripts/replica.py` according to the [Tool Interface](references/tools.md). Under the benchmark protocol (`R=1, C=1, L=30, K=1`), the host coding agent maintains the conversation and chooses each round's action.

1. **Select the opening objective from `task.json`.** When `observation_dtype` is `float32`, run `open --objective precision_mse`; otherwise run `open --objective scaled_mse`. Run `probe` once at the opening and continue from the returned `next_round`. Use variable descriptions, units, value ranges, and residual geometry to formulate falsifiable structural hypotheses.
2. **Compare evidence-backed structural explanations** using [Structural Diagnostics](references/structure.md). Prefer a single concise `code_executor` script that simultaneously computes candidate coordinates, verifies domains, and reports grouped residuals. When the structure is already clear, submit candidate formulas in the same turn. Preserve diagnostic inputs and outputs for reuse.
3. **Register short formulas early.** Once data evidence supports a transformation, substitute the relation back to the original target and immediately register the short formula via `evaluate_formula` or `submit_formula`. Separate direct candidate registration from expensive PySR or SINDy calls. Confirm the short expression is recorded in the round ledger before invoking search tools on unexplained low-dimensional residuals; after search returns, read full-precision formulas from structured records and evaluate them back on the original target.
4. **Refine iteratively from grouped residuals, domains, and ledger scores.** Reuse statistics computed on identical inputs. If consecutive checks fail to separate competing hypotheses, switch transformations or inspect missing additive/multiplicative terms. Every free parameter should be justified by inspectable residual reductions. Near observation-precision floor, retain fixed compact forms and focus compute on domain edge cases and high-error groups.
5. **Respect stopping and budget rules.** Call `finalize` once the top candidate reaches exactly zero training MSE or after completing tool batch 30. After a timeout, submit a narrowed diagnostic. Near the response-budget limit, prioritize registering the strongest verified candidate(s); if the response budget expires, the host launcher retains the top ranked full-precision candidate and provenance ledger.

## Ranking & Parsimony Discipline

Candidates are ranked by full validation-set scale-normalized squared error (`scaled_mse`), expression complexity, and insertion order. Under `precision_mse`, when two scored expressions share the same structure within float32 observation precision (`(2 * eps_float32)^2` on both train and validation), the compact form omitting near-zero fitted additive terms is preferred. Tool feedback preserves raw MSE alongside normalized scores, and independent evaluation also replays naive `raw_mse` selection on the identical candidate ledger. Repeated additive terms with shared factors may be merged, refitted on training data, and scored as an additional candidate.

## Data Split Discipline

Inspect `train.csv` and `valid.csv` directly to understand sample behavior. Run custom diagnostics via `code_executor`. Consistent with the upstream SRHarness protocol, `code_executor`, PySR, and SINDy operate on the combined observed split, whereas formula evaluation fits free parameters on the training split only and reports train and validation errors separately. External ID, OOD, and ground-truth symbolic checks are held strictly outside the search environment.

> **Benchmark Provenance**: The verbatim frozen v0.3.2 prompt documents executed in our 9-run LLM-SRBench experiments are preserved in [references/frozen-v0.3.2-zh/](references/frozen-v0.3.2-zh/).
