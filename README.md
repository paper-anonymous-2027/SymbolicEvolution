# SymbolicEvolution

**Portable Agent Skills for Symbolic Regression Across General-Purpose Coding Agents (Codex & Claude Code)**

> **Anonymous Artifact Notice**: This repository is prepared for double-blind peer review. All author identities, institutional references, and local machine paths have been scrubbed.

![SymbolicEvolution Framework](assets/symbolic-evolution-framework.png)

*Figure 1: Overview of **SymbolicEvolution** — decoupling scientific symbolic regression into portable **Skill Guidelines** (`Search Workflow`, `Diagnostic Rules`), reusable **Domain Scripts** (`Warm-Start`, `Candidate Pool`, `Unified Tools`), and an autonomous **Coding Agent Dynamic Loop** (`Propose & Decide` → `Fit & Test` → `Reflect & Refine`). Vector PDF: [assets/symbolic-evolution-framework.pdf](assets/symbolic-evolution-framework.pdf).*

---

## Quick Start (`npm install`)

Zero external Node.js dependencies (requires Node.js ≥ 18). Install directly via **`npm install`** or the open **`npx skills`** CLI:

### Option 1: Install via `npm install` (Project or Global)

```bash
# Install into your project (auto-syncs default Full Skill to .agents/skills/symbolic-evolution)
npm install github:paper-anonymous-2027/SymbolicEvolution

# Install all 3 ablation variants into Codex, Claude Code, and universal .agents/skills/
npx symbolic-evolution install --variant all --target all --scope project
```

Or install globally as a CLI tool:

```bash
npm install -g github:paper-anonymous-2027/SymbolicEvolution

# Install the main Full Skill globally for Codex, Claude Code, and universal Agent Skills
symbolic-evolution install --variant full-skill --target all --scope global

# Or install all 3 ablation variants side-by-side
symbolic-evolution install --variant all --target all --scope global
```

### Option 2: Install via Agent Skills CLI (`npx skills`)

```bash
npx skills add paper-anonymous-2027/SymbolicEvolution
```

### CLI Commands

```bash
symbolic-evolution list        # Inspect all 3 bundled ablation variants and headline SA scores
symbolic-evolution verify      # Verify skill files, results bundle, and Python runtime dependencies
symbolic-evolution results     # Print the verified 9-run LLM-SRBench summary table in terminal
symbolic-evolution install     # Install chosen variant(s) to agents / claude / codex skill dirs
symbolic-evolution uninstall   # Remove installed skill(s) cleanly
```

---

## Three Bundled Ablation Skill Variants

This repository packages all **three ablation configurations** evaluated in our paper so reviewers and practitioners can inspect, install, and compare each component cleanly:

| Variant ID | Skill Folder | Ablation Arm | Included Components | DeepSeek Codex SA | DeepSeek Claude Code SA |
| --- | --- | --- | --- | ---: | ---: |
| `native-agent` | [`skills/symbolic-evolution-native`](skills/symbolic-evolution-native/SKILL.md) | **Arm 1: Native Agent** | Minimal candidate scoring interface (`status`, `submit FORMULA [--fit]`, `finalize`) only; no domain probes, no search adapters, no workflow/diagnostic docs | 202/351 (57.55%) | 208/351 (59.26%) |
| `scripts-only` | [`skills/symbolic-evolution-scripts-only`](skills/symbolic-evolution-scripts-only/SKILL.md) | **Arm 2: Scripts Only** | Unified 9-tool adapter (`replica.py`), bounded training-only warm-start probes (`structural_probe.py`, `compositional_probe.py`, `kinetics_probe.py`, `dynamics_basis.py`), candidate ledger & `scaled_mse`/`precision_mse` ranking; **no custom 5-step workflow or structural diagnostic rules** | 251/351 (71.51%) | 258/351 (73.50%) |
| `full-skill` | [`skills/symbolic-evolution`](skills/symbolic-evolution/SKILL.md) | **Arm 3: Full Skill (v0.3.2)** | Complete domain scripts **+** 5-step search workflow (`SKILL.md`) **+** complete tool protocol (`references/tools.md`) **+** structural, anonymous-variable & dynamics diagnostic guidelines (`references/structure.md`) | **255/351 (72.65%)** | **262/351 (74.64%)** |

> Verbatim frozen v0.3.2 Chinese prompt documents executed during the 9 benchmark runs are archived in [`skills/symbolic-evolution/references/frozen-v0.3.2-zh/`](skills/symbolic-evolution/references/frozen-v0.3.2-zh/) alongside clean English specifications.

Install a specific ablation variant directly:

```bash
symbolic-evolution install --variant full-skill    --target codex,claude
symbolic-evolution install --variant scripts-only  --target codex,claude
symbolic-evolution install --variant native-agent  --target codex,claude
```

---

## Verified 9-Run Benchmark Results (LLM-SRBench, 351 Tasks)

All 9 runs use the identical frozen **351 LLM-SRBench** suite (`LSR-Synth`: 129, `LSR-Transform`: 111, `LSR-Transform-Anon`: 111), `seed=26091320`, 80/20 train/val `split_seed=42`, budget `R1-C1-L30-K1`, and strict offline numeric equivalence (`llm_judge=False`). Planned denominators are `/351` (missing or unsubmitted tasks count as failure).

| Model | Host | Configuration | Overall SA (/351) | Scorable | Synth (129) | Transform (111) | Transform-Anon (111) | Mean OOD ACC0.1 (Synth) | Counterfactual `raw_mse` SA |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| DeepSeek V4.1 Flash | Codex | Native Agent | 202/351 (57.55%) | 348 | 32/129 | 99/111 | 71/111 | 84.87% | 200/351 |
| DeepSeek V4.1 Flash | Codex | Scripts Only | 251/351 (71.51%) | 347 | 48/129 | 105/111 | 98/111 | 88.22% | 256/351 |
| DeepSeek V4.1 Flash | Codex | **Full Skill 0.3.2** | **255/351 (72.65%)** | **351** | 45/129 | 105/111 | **105/111** | **91.51%** | 252/351 |
| DeepSeek V4.1 Flash | Claude Code | Native Agent | 208/351 (59.26%) | 326 | 28/129 | 107/111 | 73/111 | 77.58% | 207/351 |
| DeepSeek V4.1 Flash | Claude Code | Scripts Only | 258/351 (73.50%) | 327 | 44/129 | 109/111 | 105/111 | 93.07% | 257/351 |
| DeepSeek V4.1 Flash | Claude Code | **Full Skill 0.3.2** | **262/351 (74.64%)** | **350** | **53/129** | 106/111 | 103/111 | **92.56%** | 258/351 |
| GLM-5.3 Flash | Codex | **Full Skill 0.3.2** | **244/351 (69.52%)** | 346 | 42/129 | 107/111 | 95/111 | 90.53% | 241/351 |
| GLM-5.3 Flash | Claude Code | **Full Skill 0.3.2** | **248/351 (70.66%)** | **350** | 47/129 | 105/111 | 96/111 | **93.06%** | 247/351 |
| DeepSeek V4.1 Flash | SRHarness | Local Native Baseline | 226/351 (64.39%) | 350 | 27/129 | 106/111 | 93/111 | 91.76% | — |

### Headline Empirical Findings

- **Substantial gain over both Native Agents and dedicated SRHarness**: On DeepSeek V4.1 Flash, Full Skill achieves **72.65%** on Codex (**+15.10 pp** over Native, **+8.26 pp** over local SRHarness) and **74.64%** on Claude Code (**+15.38 pp** over Native, **+10.26 pp** over local SRHarness).
- **Host-agnostic and cross-model portability**: Running the exact untouched Skill 0.3.2 package on **GLM-5.3 Flash** reaches **244/351 (69.52%)** on Codex and **248/351 (70.66%)** on Claude Code — both exceeding the DeepSeek V4.1 Flash local native SRHarness baseline (`226/351 = 64.39%`).
- **Clear mechanistic separation in the 3-arm ablation**:
  1. `Native -> Scripts Only` delivers the primary symbolic recovery leap (**+50/344** paired on Codex, **+36/304** paired on Claude Code), concentrated in `Transform-Anon` and `LSR-Synth`.
  2. `Scripts Only -> Full Skill` eliminates empty-budget registration collapse (**24 -> 1** unscored on Claude Code, **4 -> 0** on Codex) and boosts **paired `LSR-Synth` OOD `ACC0.1`** by **+3.98 pp** on Codex (`88.12% -> 92.11%`, n=119) and **+2.85 pp** on Claude Code (`93.00% -> 95.86%`, n=108).
- **Deterministic selection gain (`raw_mse` counterfactual replay)**: Replacing `scaled_mse`/`precision_mse` with naive `raw_mse` on identical candidate ledgers reduces SA across every Full Skill run by 1–4 tasks.
- **Independent numerical replay verification**: All **2,050 submitted formulas** across the 6 DeepSeek ablation runs were independently re-evaluated on frozen HDF5 splits within `rtol=1e-10, atol=1e-15`.

See [results/README.md](results/README.md) and the full per-case 351 × 9 matrix in [results/per_case_matrix_351x9.csv](results/per_case_matrix_351x9.csv).

---

## Python Runtime Requirements (for Executing Skill Scripts)

Installing the skills via `npm install` requires only Node.js ≥ 18. Executing the underlying symbolic regression probes and tool adapter (`scripts/replica.py`) requires Python 3.10+ with:

- `numpy`, `scipy`
- Upstream `sr_harness` and `sr_harness_engine` runtime (`PYTHONPATH` pointing to the SRHarness `src/` directory, plus optional PySR/Julia and SINDy environments for search tools).

Set environment variables when invoking `replica.py`:

```bash
export SR_REPLICA_PYTHON=python3
export SR_REPLICA_SCRIPT=/path/to/symbolic-evolution/scripts/replica.py
export SR_REPLICA_INPUT=/path/to/task_input
export SR_REPLICA_RECORDS=/path/to/records

"$SR_REPLICA_PYTHON" "$SR_REPLICA_SCRIPT" --input "$SR_REPLICA_INPUT" --records "$SR_REPLICA_RECORDS" open --objective scaled_mse
"$SR_REPLICA_PYTHON" "$SR_REPLICA_SCRIPT" --input "$SR_REPLICA_INPUT" --records "$SR_REPLICA_RECORDS" probe
"$SR_REPLICA_PYTHON" "$SR_REPLICA_SCRIPT" --input "$SR_REPLICA_INPUT" --records "$SR_REPLICA_RECORDS" status
```

---

## Repository Structure

```text
SymbolicEvolution/
├── package.json                                  # npm package definition (`symbolic-evolution`)
├── index.js                                      # Programmatic Node.js API
├── bin/symbolic-evolution.js                     # CLI installer, verifier, and results viewer
├── scripts/postinstall.js                        # Safe consumer-project skill sync hook
├── assets/
│   ├── symbolic-evolution-framework.png          # Figure 1 (400 DPI PNG)
│   └── symbolic-evolution-framework.pdf          # Figure 1 (Vector PDF)
├── skills/
│   ├── symbolic-evolution/                       # Arm 3: Full Skill (v0.3.2)
│   ├── symbolic-evolution-scripts-only/          # Arm 2: Scripts Only ablation
│   └── symbolic-evolution-native/                # Arm 1: Native Agent baseline ablation
└── results/
    ├── README.md                                 # Complete 9-run verified report & tables
    ├── nine_runs_summary.json                    # Structured 9-run + subdomain + paired stats
    ├── per_case_matrix_351x9.csv                 # Complete 351-task × 9-run matrix
    ├── ablation_paired_comparison.json           # Paired ablation report
    ├── score_replay_audit_2050.json              # 2,050-formula exact numerical replay audit
    ├── glm_cross_model_summary.json              # GLM-5.3 cross-model summary & audit note
    └── srharness_matched350_comparison.json      # Matched-350 SRHarness comparison
```

## License

Released under the [MIT License](LICENSE).
