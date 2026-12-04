"use strict";

const fs = require("fs");
const os = require("os");
const path = require("path");

const PACKAGE_ROOT = __dirname;
const SKILLS_ROOT = path.join(PACKAGE_ROOT, "skills");
const RESULTS_ROOT = path.join(PACKAGE_ROOT, "results");

const VARIANTS = {
  "full-skill": {
    id: "full-skill",
    skillName: "symbolic-evolution",
    ablationArm: "Full Skill (v0.3.2)",
    dir: path.join(SKILLS_ROOT, "symbolic-evolution"),
    summary:
      "Complete SymbolicEvolution skill: 5-step search workflow, structural & dynamics diagnostic rules, warm-start probes, scaled/precision ranking, and unified 9-tool adapter.",
    benchmarkSA: {
      "DeepSeek V4.1 Flash + Codex": "255/351 (72.65%)",
      "DeepSeek V4.1 Flash + Claude Code": "262/351 (74.64%)",
      "GLM-5.3 Flash + Codex": "244/351 (69.52%)",
      "GLM-5.3 Flash + Claude Code": "248/351 (70.66%)"
    }
  },
  "scripts-only": {
    id: "scripts-only",
    skillName: "symbolic-evolution-scripts-only",
    ablationArm: "Scripts Only (Ablation Arm 2)",
    dir: path.join(SKILLS_ROOT, "symbolic-evolution-scripts-only"),
    summary:
      "Domain scripts without custom workflow or structural diagnostic rules: retains warm-start probes, candidate ledger, scaled/precision ranking, and unified 9-tool adapter.",
    benchmarkSA: {
      "DeepSeek V4.1 Flash + Codex": "251/351 (71.51%)",
      "DeepSeek V4.1 Flash + Claude Code": "258/351 (73.50%)"
    }
  },
  "native-agent": {
    id: "native-agent",
    skillName: "symbolic-evolution-native",
    ablationArm: "Native Agent Baseline (Ablation Arm 1)",
    dir: path.join(SKILLS_ROOT, "symbolic-evolution-native"),
    summary:
      "Minimal candidate submission baseline: exposes only status, submit FORMULA [--fit], and finalize with no domain probes, search tools, or diagnostic guidelines.",
    benchmarkSA: {
      "DeepSeek V4.1 Flash + Codex": "202/351 (57.55%)",
      "DeepSeek V4.1 Flash + Claude Code": "208/351 (59.26%)"
    }
  }
};

const ALIASES = {
  full: "full-skill",
  "full-skill": "full-skill",
  "symbolic-evolution": "full-skill",
  scripts: "scripts-only",
  "scripts-only": "scripts-only",
  "symbolic-evolution-scripts-only": "scripts-only",
  native: "native-agent",
  "native-agent": "native-agent",
  "symbolic-evolution-native": "native-agent"
};

const TARGET_SUBDIRS = {
  agents: path.join(".agents", "skills"),
  claude: path.join(".claude", "skills"),
  codex: path.join(".codex", "skills")
};

function resolveVariantIds(variantSpec = "full-skill") {
  if (variantSpec === "all") {
    return ["full-skill", "scripts-only", "native-agent"];
  }
  const parts = String(variantSpec)
    .split(",")
    .map((s) => s.trim().toLowerCase())
    .filter(Boolean);
  const resolved = [];
  for (const part of parts) {
    if (part === "all") {
      return ["full-skill", "scripts-only", "native-agent"];
    }
    const id = ALIASES[part];
    if (!id) {
      throw new Error(
        `Unknown variant "${part}". Valid variants: full-skill, scripts-only, native-agent, all.`
      );
    }
    if (!resolved.includes(id)) {
      resolved.push(id);
    }
  }
  return resolved.length ? resolved : ["full-skill"];
}

function resolveTargets(targetSpec = "agents") {
  if (targetSpec === "all") {
    return ["agents", "claude", "codex"];
  }
  const parts = String(targetSpec)
    .split(",")
    .map((s) => s.trim().toLowerCase())
    .filter(Boolean);
  const resolved = [];
  for (const part of parts) {
    if (part === "all") {
      return ["agents", "claude", "codex"];
    }
    if (!TARGET_SUBDIRS[part]) {
      throw new Error(
        `Unknown target "${part}". Valid targets: agents, claude, codex, all.`
      );
    }
    if (!resolved.includes(part)) {
      resolved.push(part);
    }
  }
  return resolved.length ? resolved : ["agents"];
}

function copyDirRecursive(src, dest) {
  fs.mkdirSync(dest, { recursive: true });
  for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
    if (entry.name === "__pycache__" || entry.name.endsWith(".pyc")) {
      continue;
    }
    const srcPath = path.join(src, entry.name);
    const destPath = path.join(dest, entry.name);
    if (entry.isDirectory()) {
      copyDirRecursive(srcPath, destPath);
    } else if (entry.isFile()) {
      fs.copyFileSync(srcPath, destPath);
    }
  }
}

function installSkills(options = {}) {
  const {
    variant = "full-skill",
    target = "agents",
    scope = "project",
    cwd = process.cwd(),
    destDir = null,
    force = true
  } = options;

  const variantIds = resolveVariantIds(variant);
  const installed = [];

  if (destDir) {
    const base = path.resolve(destDir);
    for (const id of variantIds) {
      const meta = VARIANTS[id];
      const outPath = path.join(base, meta.skillName);
      if (force && fs.existsSync(outPath)) {
        fs.rmSync(outPath, { recursive: true, force: true });
      }
      copyDirRecursive(meta.dir, outPath);
      installed.push({ variant: id, skillName: meta.skillName, target: "custom", path: outPath });
    }
    return installed;
  }

  const targets = resolveTargets(target);
  const baseRoot = scope === "global" ? os.homedir() : path.resolve(cwd);

  for (const tgt of targets) {
    const skillsParent = path.join(baseRoot, TARGET_SUBDIRS[tgt]);
    for (const id of variantIds) {
      const meta = VARIANTS[id];
      const outPath = path.join(skillsParent, meta.skillName);
      if (force && fs.existsSync(outPath)) {
        fs.rmSync(outPath, { recursive: true, force: true });
      }
      copyDirRecursive(meta.dir, outPath);
      installed.push({ variant: id, skillName: meta.skillName, target: tgt, path: outPath });
    }
  }

  return installed;
}

function uninstallSkills(options = {}) {
  const {
    variant = "all",
    target = "all",
    scope = "project",
    cwd = process.cwd(),
    destDir = null
  } = options;

  const variantIds = resolveVariantIds(variant);
  const removed = [];

  if (destDir) {
    const base = path.resolve(destDir);
    for (const id of variantIds) {
      const meta = VARIANTS[id];
      const outPath = path.join(base, meta.skillName);
      if (fs.existsSync(outPath)) {
        fs.rmSync(outPath, { recursive: true, force: true });
        removed.push({ variant: id, skillName: meta.skillName, target: "custom", path: outPath });
      }
    }
    return removed;
  }

  const targets = resolveTargets(target);
  const baseRoot = scope === "global" ? os.homedir() : path.resolve(cwd);

  for (const tgt of targets) {
    const skillsParent = path.join(baseRoot, TARGET_SUBDIRS[tgt]);
    for (const id of variantIds) {
      const meta = VARIANTS[id];
      const outPath = path.join(skillsParent, meta.skillName);
      if (fs.existsSync(outPath)) {
        fs.rmSync(outPath, { recursive: true, force: true });
        removed.push({ variant: id, skillName: meta.skillName, target: tgt, path: outPath });
      }
    }
  }

  return removed;
}

function getSkillPath(variant = "full-skill") {
  const [id] = resolveVariantIds(variant);
  return VARIANTS[id].dir;
}

function listVariants() {
  return Object.values(VARIANTS);
}

function loadResultsSummary() {
  const summaryPath = path.join(RESULTS_ROOT, "nine_runs_summary.json");
  return JSON.parse(fs.readFileSync(summaryPath, "utf8"));
}

module.exports = {
  PACKAGE_ROOT,
  SKILLS_ROOT,
  RESULTS_ROOT,
  VARIANTS,
  resolveVariantIds,
  resolveTargets,
  installSkills,
  uninstallSkills,
  getSkillPath,
  listVariants,
  loadResultsSummary
};
