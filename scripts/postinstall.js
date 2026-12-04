"use strict";

const path = require("path");
const { PACKAGE_ROOT, installSkills } = require("../index");

function main() {
  if (process.env.SYMBOLIC_EVOLUTION_SKIP_POSTINSTALL === "1") {
    return;
  }

  const isGlobal = process.env.npm_config_global === "true";
  const initCwd = process.env.INIT_CWD ? path.resolve(process.env.INIT_CWD) : null;
  const pkgRoot = path.resolve(PACKAGE_ROOT);

  if (isGlobal) {
    console.log("[symbolic-evolution] Installed globally.");
    console.log("  Install default Full Skill into Codex, Claude Code & Agents:");
    console.log("    symbolic-evolution install --variant full-skill --target all --scope global");
    console.log("  Install all 3 ablation variants (full-skill, scripts-only, native-agent):");
    console.log("    symbolic-evolution install --variant all --target all --scope global");
    return;
  }

  // Only auto-sync when installed as a dependency in an external consumer project.
  if (!initCwd || initCwd === pkgRoot || pkgRoot.startsWith(initCwd + path.sep) && !pkgRoot.includes(`${path.sep}node_modules${path.sep}`)) {
    return;
  }

  try {
    const installed = installSkills({
      variant: process.env.SYMBOLIC_EVOLUTION_VARIANT || "full-skill",
      target: process.env.SYMBOLIC_EVOLUTION_TARGET || "agents",
      scope: "project",
      cwd: initCwd
    });
    for (const item of installed) {
      console.log(`[symbolic-evolution] Ready: ${item.skillName} -> ${path.relative(initCwd, item.path)}`);
    }
    console.log("[symbolic-evolution] Tip: run `npx symbolic-evolution install --variant all --target all` to also install ablation arms (scripts-only, native-agent) for Codex & Claude Code.");
  } catch (err) {
    console.warn(`[symbolic-evolution] postinstall sync skipped: ${err.message}`);
  }
}

main();
