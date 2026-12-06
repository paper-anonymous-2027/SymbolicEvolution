# SymbolicEvolution

Portable Agent Skills for symbolic regression across general-purpose coding agents (anonymous double-blind release).

![SymbolicEvolution Framework](assets/symbolic-evolution-framework.png)

## Install & Skills

```bash
npm install github:paper-anonymous-2027/SymbolicEvolution
npx symbolic-evolution install --variant all --target all
# or: npx skills add paper-anonymous-2027/SymbolicEvolution
```

Three ablation skill variants are bundled:

- **Full Skill (`full-skill`)**: [`skills/symbolic-evolution`](skills/symbolic-evolution/SKILL.md) — workflow, diagnostic rules, warm-start probes, and unified tools.
- **Scripts Only (`scripts-only`)**: [`skills/symbolic-evolution-scripts-only`](skills/symbolic-evolution-scripts-only/SKILL.md) — warm-start probes and unified tools without custom workflow/diagnostic rules.
- **Native Agent (`native-agent`)**: [`skills/symbolic-evolution-native`](skills/symbolic-evolution-native/SKILL.md) — minimal `status / submit / finalize` baseline interface only.

## Results

![Main Results Overview](assets/results-overview.png)

<p align="center">
  <img src="assets/ablation-domain-tooling.png" width="49%" alt="Domain Tooling Ablation" />
  <img src="assets/ablation-skill-guidelines.png" width="49%" alt="Skill Guidelines Ablation" />
</p>

LLM-SRBench (351 tasks: 129 Synth, 111 Transform, 111 Transform-Anon; `seed=26091320`, `R1-C1-L30-K1`, offline numeric equivalence):

| Model | Host | Configuration | Overall SA (/351) | Synth (129) | Transform (111) | Transform-Anon (111) | Synth OOD ACC0.1 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| DeepSeek V4.1 Flash | Codex | Native Agent | 202/351 (57.55%) | 32 | 99 | 71 | 84.87% |
| DeepSeek V4.1 Flash | Codex | Scripts Only | 251/351 (71.51%) | 48 | 105 | 98 | 88.22% |
| DeepSeek V4.1 Flash | Codex | **Full Skill** | **255/351 (72.65%)** | 45 | 105 | **105** | **91.51%** |
| DeepSeek V4.1 Flash | Claude Code | Native Agent | 208/351 (59.26%) | 28 | 107 | 73 | 77.58% |
| DeepSeek V4.1 Flash | Claude Code | Scripts Only | 258/351 (73.50%) | 44 | 109 | 105 | 93.07% |
| DeepSeek V4.1 Flash | Claude Code | **Full Skill** | **262/351 (74.64%)** | **53** | 106 | 103 | **92.56%** |
| GLM-5.3 Flash | Codex | **Full Skill** | **244/351 (69.52%)** | 42 | 107 | 95 | 90.53% |
| GLM-5.3 Flash | Claude Code | **Full Skill** | **248/351 (70.66%)** | 47 | 105 | 96 | **93.06%** |
| DeepSeek V4.1 Flash | SRHarness | Local Native | 226/351 (64.39%) | 27 | 106 | 93 | 91.76% |

Full paired ablations, 2,050-formula replay audit, and raw 351×9 per-case data: [results/README.md](results/README.md) · [results/per_case_matrix_351x9.csv](results/per_case_matrix_351x9.csv).
