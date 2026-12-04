#!/usr/bin/env node
"use strict";

const { spawnSync } = require("child_process");
const fs = require("fs");
const path = require("path");
const {
  RESULTS_ROOT,
  VARIANTS,
  installSkills,
  listVariants,
  loadResultsSummary,
  uninstallSkills
} = require("../index");

function printHelp() {
  console.log(`SymbolicEvolution Skill CLI (v0.3.2)

Usage:
  symbolic-evolution <command> [options]

Commands:
  list                  List all three bundled ablation skill variants and benchmark results
  install               Install one or all skill variants into agent skill directories
  uninstall             Remove installed skill variant(s) from agent skill directories
  verify                Verify bundled skill files, results bundle, and Python dependencies
  results               Print the verified 9-run LLM-SRBench results summary table
  help                  Show this help message

Install / Uninstall Options:
  --variant <name>      full-skill (default) | scripts-only | native-agent | all
  --target <host>       agents (default) | claude | codex | all
  --scope <scope>       project (default) | global
  --cwd <path>          Project root when --scope project (defaults to current working dir)
  --dir <path>          Explicit destination directory (overrides --target and --scope)

Examples:
  symbolic-evolution install --variant full-skill --target all --scope project
  symbolic-evolution install --variant all --target claude,codex --scope global
  symbolic-evolution verify
  symbolic-evolution results
`);
}

function parseArgs(argv) {
  const command = argv[0] || "help";
  const opts = {};
  for (let i = 1; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "-h" || arg === "--help") {
      return { command: "help", opts };
    }
    if (arg.startsWith("--")) {
      const key = arg.slice(2);
      const next = argv[i + 1];
      if (next && !next.startsWith("--")) {
        opts[key] = next;
        i += 1;
      } else {
        opts[key] = true;
      }
    }
  }
  return { command, opts };
}

function cmdList() {
  console.log("Bundled SymbolicEvolution Ablation Skill Variants:\n");
  for (const v of listVariants()) {
    console.log(`  - ${v.id}  (skill name: ${v.skillName})`);
    console.log(`    Role:    ${v.ablationArm}`);
    console.log(`    Path:    ${v.dir}`);
    console.log(`    Summary: ${v.summary}`);
    for (const [k, val] of Object.entries(v.benchmarkSA)) {
      console.log(`    SA [${k}]: ${val}`);
    }
    console.log("");
  }
}

function cmdInstall(opts) {
  const installed = installSkills({
    variant: opts.variant || "full-skill",
    target: opts.target || "agents",
    scope: opts.scope || "project",
    cwd: opts.cwd || process.cwd(),
    destDir: opts.dir || null
  });
  console.log(`Installed ${installed.length} skill installation(s):`);
  for (const item of installed) {
    console.log(`  [${item.variant}] (${item.target}) -> ${item.path}`);
  }
}

function cmdUninstall(opts) {
  const removed = uninstallSkills({
    variant: opts.variant || "all",
    target: opts.target || "all",
    scope: opts.scope || "project",
    cwd: opts.cwd || process.cwd(),
    destDir: opts.dir || null
  });
  if (!removed.length) {
    console.log("No matching installed SymbolicEvolution skills found.");
    return;
  }
  console.log(`Removed ${removed.length} skill installation(s):`);
  for (const item of removed) {
    console.log(`  [${item.variant}] (${item.target}) -x ${item.path}`);
  }
}

function cmdVerify() {
  let ok = true;
  console.log("Verifying bundled skill variants...");
  const requiredByVariant = {
    "full-skill": [
      "SKILL.md",
      "references/tools.md",
      "references/structure.md",
      "scripts/replica.py",
      "scripts/structural_probe.py",
      "scripts/compositional_probe.py",
      "scripts/kinetics_probe.py",
      "scripts/dynamics_basis.py"
    ],
    "scripts-only": [
      "SKILL.md",
      "scripts/replica.py",
      "scripts/structural_probe.py",
      "scripts/compositional_probe.py",
      "scripts/kinetics_probe.py",
      "scripts/dynamics_basis.py"
    ],
    "native-agent": [
      "SKILL.md",
      "scripts/score_client.py",
      "scripts/evaluator/score_server.py",
      "scripts/evaluator/score_once.py",
      "scripts/evaluator/replica.py"
    ]
  };

  for (const [id, files] of Object.entries(requiredByVariant)) {
    const base = VARIANTS[id].dir;
    const missing = files.filter((rel) => !fs.existsSync(path.join(base, rel)));
    if (missing.length) {
      ok = false;
      console.error(`  [FAIL] ${id}: missing ${missing.join(", ")}`);
    } else {
      console.log(`  [OK]   ${id} (${files.length} core files verified)`);
    }
  }

  console.log("\nVerifying benchmark results bundle...");
  const resultFiles = [
    "README.md",
    "nine_runs_summary.json",
    "per_case_matrix_351x9.csv",
    "ablation_paired_comparison.json",
    "score_replay_audit_2050.json",
    "glm_cross_model_summary.json",
    "srharness_matched350_comparison.json"
  ];
  for (const file of resultFiles) {
    const full = path.join(RESULTS_ROOT, file);
    if (!fs.existsSync(full)) {
      ok = false;
      console.error(`  [FAIL] results/${file} missing`);
    } else {
      console.log(`  [OK]   results/${file}`);
    }
  }

  console.log("\nChecking Python runtime availability (optional for inspecting docs; required for running scripts)...");
  const pyCheck = spawnSync(
    "python3",
    [
      "-c",
      "import importlib.util as u, sys; mods=['numpy','scipy','sr_harness','sr_harness_engine']; print({m: bool(u.find_spec(m)) for m in mods})"
    ],
    { encoding: "utf8" }
  );
  if (pyCheck.status === 0) {
    console.log(`  python3 detected: ${pyCheck.stdout.trim()}`);
  } else {
    console.log("  python3 not found on PATH (install Python 3.10+ with numpy, scipy, and SRHarness engine to execute probes).");
  }

  if (!ok) {
    process.exitCode = 1;
  } else {
    console.log("\nVerification passed.");
  }
}

function cmdResults() {
  const data = loadResultsSummary();
  console.log(`SymbolicEvolution Verified Results (${data.benchmark.tasks_per_run} LLM-SRBench tasks, seed=${data.benchmark.seed}, ${data.benchmark.budget}):\n`);
  const header = `${"Model".padEnd(21)} ${"Host".padEnd(13)} ${"Configuration".padEnd(18)} ${"SA (/351)".padStart(16)} ${"Scorable".padStart(9)} ${"Synth OOD ACC0.1".padStart(17)}`;
  console.log(header);
  console.log("-".repeat(header.length));
  for (const r of data.runs) {
    const sa = `${r.sa_count}/${r.planned_total} (${r.sa_pct.toFixed(2)}%)`;
    const ood = `${r.mean_ood_acc01_synth_pct.toFixed(2)}%`;
    console.log(
      `${r.model.padEnd(21)} ${r.host.padEnd(13)} ${r.configuration.padEnd(18)} ${sa.padStart(16)} ${String(r.scorable).padStart(9)} ${ood.padStart(17)}`
    );
  }
}

try {
  const { command, opts } = parseArgs(process.argv.slice(2));
  switch (command) {
    case "list":
      cmdList();
      break;
    case "install":
      cmdInstall(opts);
      break;
    case "uninstall":
      cmdUninstall(opts);
      break;
    case "verify":
      cmdVerify();
      break;
    case "results":
      cmdResults();
      break;
    case "help":
    default:
      printHelp();
      break;
  }
} catch (err) {
  console.error(`Error: ${err.message}`);
  process.exit(1);
}
