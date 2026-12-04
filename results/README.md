# Verified Experimental Results (All 9 LLM-SRBench Runs)

Every figure in this directory is programmatically verified across **351 LLM-SRBench tasks per run** (`LSR-Synth`: 129, `LSR-Transform`: 111, `LSR-Transform-Anon`: 111; `seed=26091320`, 80/20 train/val `split_seed=42`, budget `R1-C1-L30-K1`). Symbolic Accuracy (`SA`) is evaluated strictly offline via numeric equivalence (`llm_judge=False`). Planned denominators are `/351` (missing or unsubmitted tasks count as failure), with jointly scorable paired counts reported alongside.

## Bundled Evidence Files

- [nine_runs_summary.json](nine_runs_summary.json): Machine-readable summary across all 9 runs, 4 `LSR-Synth` subdomains, and 10 paired head-to-head comparisons.
- [per_case_matrix_351x9.csv](per_case_matrix_351x9.csv): Complete 351-task × 9-run per-case evaluation matrix (SA, ID/OOD NMSE, ID/OOD `ACC0.1`, counterfactual `raw_mse` SA, model responses, and tool batches).
- [ablation_paired_comparison.json](ablation_paired_comparison.json): Paired ablation metrics across Codex and Claude Code (`Native Agent -> Scripts Only -> Full Skill 0.3.2`).
- [score_replay_audit_2050.json](score_replay_audit_2050.json): Independent exact numerical replay audit of 2,050 submitted formulas against frozen HDF5 splits (`rtol=1e-10, atol=1e-15`).
- [glm_cross_model_summary.json](glm_cross_model_summary.json): Cross-model verification on GLM-5.3 Flash (including transparent single-response ledger receipt disclosure on `transform_anon--case_163`).
- [srharness_matched350_comparison.json](srharness_matched350_comparison.json): Matched-350 head-to-head comparison against the local native SRHarness baseline (`synth--case_053` / `CRK28` excluded where missing in native baseline).

---

## 1. Main Results Across All 9 Runs (Planned Denominator `/351`)

| Model | Host | Configuration | Overall SA (/351) | Scorable | Synth (129) | Transform (111) | Transform-Anon (111) | Median ID NMSE | Mean ID ACC0.1 | Median OOD NMSE (Synth) | Mean OOD ACC0.1 (Synth) | Counterfactual `raw_mse` SA |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| DeepSeek V4.1 Flash | Codex | Native Agent | **202/351 (57.55%)** | 348 | 32/129 (24.8%) | 99/111 (89.2%) | 71/111 (64.0%) | 6.80e-14 | 95.57% | 6.93e-07 | 84.87% | 200/351 |
| DeepSeek V4.1 Flash | Codex | Scripts Only | **251/351 (71.51%)** | 347 | 48/129 (37.2%) | 105/111 (94.6%) | 98/111 (88.3%) | 1.66e-14 | 97.64% | 4.85e-09 | 88.22% | 256/351 |
| DeepSeek V4.1 Flash | Codex | Full Skill 0.3.2 | **255/351 (72.65%)** | 351 | 45/129 (34.9%) | 105/111 (94.6%) | 105/111 (94.6%) | 1.66e-14 | 97.57% | 4.31e-09 | 91.51% | 252/351 |
| DeepSeek V4.1 Flash | Claude Code | Native Agent | **208/351 (59.26%)** | 326 | 28/129 (21.7%) | 107/111 (96.4%) | 73/111 (65.8%) | 6.93e-14 | 89.77% | 2.59e-06 | 77.58% | 207/351 |
| DeepSeek V4.1 Flash | Claude Code | Scripts Only | **258/351 (73.50%)** | 327 | 44/129 (34.1%) | 109/111 (98.2%) | 105/111 (94.6%) | 1.50e-14 | 98.29% | 5.46e-09 | 93.07% | 257/351 |
| DeepSeek V4.1 Flash | Claude Code | Full Skill 0.3.2 | **262/351 (74.64%)** | 350 | 53/129 (41.1%) | 106/111 (95.5%) | 103/111 (92.8%) | 1.62e-14 | 97.63% | 3.52e-09 | 92.56% | 258/351 |
| GLM-5.3 Flash | Codex | Full Skill 0.3.2 | **244/351 (69.52%)** | 346 | 42/129 (32.6%) | 107/111 (96.4%) | 95/111 (85.6%) | 2.49e-14 | 95.27% | 1.03e-08 | 90.53% | 241/351 |
| GLM-5.3 Flash | Claude Code | Full Skill 0.3.2 | **248/351 (70.66%)** | 350 | 47/129 (36.4%) | 105/111 (94.6%) | 96/111 (86.5%) | 2.45e-14 | 96.40% | 1.02e-08 | 93.06% | 247/351 |
| DeepSeek V4.1 Flash | SRHarness | Local Native | **226/351 (64.39%)** | 350 | 27/129 (20.9%) | 106/111 (95.5%) | 93/111 (83.8%) | 3.25e-14 | 96.09% | 1.03e-07 | 91.76% | — |

---

## 2. Fine-Grained `LSR-Synth` Subdomain Breakdown (SA & Mean OOD `ACC0.1`)

| Model | Host | Configuration | `bio_pop_growth` (24) | `chem_react` (36) | `matsci` (25) | `phys_osc` (44) |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| DeepSeek V4.1 Flash | Codex | Native Agent | 4/24 (88.7%) | 15/36 (79.3%) | 3/25 (93.5%) | 10/44 (82.5%) |
| DeepSeek V4.1 Flash | Codex | Scripts Only | 5/24 (78.9%) | 17/36 (88.5%) | 2/25 (96.2%) | 24/44 (88.5%) |
| DeepSeek V4.1 Flash | Codex | Full Skill 0.3.2 | 5/24 (84.6%) | 16/36 (90.8%) | 0/25 (100.0%) | 24/44 (91.2%) |
| DeepSeek V4.1 Flash | Claude Code | Native Agent | 4/24 (71.2%) | 14/36 (75.4%) | 2/25 (95.8%) | 8/44 (72.1%) |
| DeepSeek V4.1 Flash | Claude Code | Scripts Only | 5/24 (91.6%) | 17/36 (92.7%) | 2/25 (100.0%) | 20/44 (90.1%) |
| DeepSeek V4.1 Flash | Claude Code | Full Skill 0.3.2 | 6/24 (95.3%) | 19/36 (84.2%) | 2/25 (100.0%) | 26/44 (93.5%) |
| GLM-5.3 Flash | Codex | Full Skill 0.3.2 | 4/24 (84.1%) | 15/36 (87.8%) | 0/25 (97.1%) | 23/44 (92.9%) |
| GLM-5.3 Flash | Claude Code | Full Skill 0.3.2 | 6/24 (87.1%) | 16/36 (91.3%) | 1/25 (100.0%) | 24/44 (93.8%) |
| DeepSeek V4.1 Flash | SRHarness | Local Native | 2/24 (92.3%) | 13/36 (92.1%) | 2/25 (100.0%) | 10/44 (86.5%) |

---

## 3. Mechanistic Ablations & Paired Comparisons

| Comparison (A -> B) | Paired Cases | Paired SA (+Gain / -Loss / Net) | Synth Net | Transform Net | Transform-Anon Net | Paired Synth OOD `ACC0.1` (A -> B) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Codex: Native -> Scripts Only | 344 | +67 / -17 (**+50**) | +16 | +7 | +27 | 85.67% -> 88.26% (+2.59 pp, n=111) |
| Codex: Scripts Only -> Full Skill | 347 | +19 / -17 (**+2**) | -3 | +0 | +5 | 88.12% -> 92.11% (**+3.98 pp**, n=119) |
| Codex: Native -> Full Skill | 348 | +71 / -19 (**+52**) | +13 | +6 | +33 | 84.71% -> 92.42% (**+7.72 pp**, n=117) |
| Claude Code: Native -> Scripts Only | 304 | +45 / -9 (**+36**) | +14 | +1 | +21 | 80.97% -> 93.51% (+12.54 pp, n=101) |
| Claude Code: Scripts Only -> Full Skill | 327 | +14 / -15 (**-1**) | +7 | -5 | -3 | 93.00% -> 95.86% (**+2.85 pp**, n=108) |
| Claude Code: Native -> Full Skill | 325 | +48 / -11 (**+37**) | +21 | -3 | +19 | 77.53% -> 94.43% (**+16.91 pp**, n=118) |
| DeepSeek: SRHarness -> Codex Full Skill | 350 | +44 / -15 (**+29**) | +18 | -1 | +12 | 91.56% -> 91.86% (+0.29 pp, n=125) |
| DeepSeek: SRHarness -> Claude Code Full Skill | 349 | +49 / -12 (**+37**) | +26 | +0 | +11 | 91.70% -> 92.50% (+0.80 pp, n=127) |
| GLM-5.3 vs SRHarness(DS): SRH -> GLM Codex Full | 345 | +38 / -18 (**+20**) | +16 | +2 | +2 | 92.34% -> 90.45% (-1.89 pp, n=125) |
| GLM-5.3 vs SRHarness(DS): SRH -> GLM Claude Code Full | 349 | +43 / -21 (**+22**) | +20 | -1 | +3 | 91.76% -> 93.01% (+1.25 pp, n=128) |

### Key Takeaways

1. **Domain Scripts drive the primary symbolic recovery leap (`Native -> Scripts Only`)**: Planned SA improves by **+49** on Codex (`202 -> 251`) and **+50** on Claude Code (`208 -> 258`), with strongest gains on `Transform-Anon` (+27 / +21 paired) and `LSR-Synth` (+16 / +14 paired).
2. **Skill Guidelines (`Scripts Only -> Full Skill`) eliminate registration collapse and substantially improve OOD generalization**:
   - Unscored registration collapses drop from **24 -> 1** on Claude Code (`23 -> 1` with zero tool batches) and **4 -> 0** on Codex.
   - Paired `LSR-Synth` OOD `ACC0.1` rises by **+3.98 pp** on Codex (`88.12% -> 92.11%`, n=119) and **+2.85 pp** on Claude Code (`93.00% -> 95.86%`, n=108).
3. **Counterfactual `raw_mse` selection replay**: Replacing scale-normalized / float32-parsimony selection (`scaled_mse` / `precision_mse`) with naive `raw_mse` on the exact same candidate ledgers drops SA on **every single Full Skill run** by 1–4 tasks (`255 -> 252`, `262 -> 258`, `244 -> 241`, `248 -> 247`).
4. **2,050-formula exact numerical replay audit**: All submitted formulas across the 6 DeepSeek ablation runs were independently re-evaluated on frozen HDF5 splits within `rtol=1e-10, atol=1e-15` (see [score_replay_audit_2050.json](score_replay_audit_2050.json)).
5. **Transparency & caveats**:
   - Local native SRHarness has 350 scorable tasks (`synth--case_053` / `CRK28` missing). On matched 350 tasks, Full Skill leads by **+29** (DeepSeek Codex), **+36** (DeepSeek Claude Code), **+18** (GLM Codex), and **+22** (GLM Claude Code).
   - On GLM-5.3 Claude Code (`transform_anon--case_163`, attempt 8), 1 observed complete HTTP response was not written to the ledger (`8,789` ledger vs `8,790` observed; `0` formula changes).
   - All 9 runs are single-seed (`seed=26091320`) evaluations.
