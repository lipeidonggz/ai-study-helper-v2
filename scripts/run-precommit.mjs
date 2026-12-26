#!/usr/bin/env node

import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { join, resolve } from "node:path";

const repositoryRoot = resolve(import.meta.dirname, "..");
const rawArgs = process.argv.slice(2);
const planOnly = rawArgs.includes("--plan");
const explicitPaths = planOnly ? rawArgs.filter((arg) => arg !== "--plan") : [];

/** 读取本次提交涉及的路径；保留删除项，避免删掉某层文件时跳过该层检查。 */
function stagedPaths() {
  const output = execGit([
    "diff",
    "--cached",
    "--name-only",
    "--no-renames",
    "-z",
  ]);
  return output.split("\0").filter(Boolean);
}

function execGit(args) {
  const result = spawnSync(
    "git",
    [
      "-c",
      "safe.directory=" + repositoryRoot.replaceAll("\\", "/"),
      ...args,
    ],
    {
      cwd: repositoryRoot,
      encoding: "utf8",
    },
  );
  if (result.status !== 0) {
    throw new Error(result.stderr.trim() || "git failed");
  }
  return result.stdout;
}

function isDocumentation(path) {
  return (
    path.startsWith("docs/") ||
    path === "AGENTS.md" ||
    path.startsWith(".github/") ||
    path === ".gitignore" ||
    path === ".gitattributes" ||
    path === ".githooks/pre-commit"
  );
}

/** 将暂存路径映射为需要运行的检查，不根据分支名或历史结果做推断。 */
function selectChecks(paths) {
  if (paths.length === 0) {
    return [];
  }
  const checks = new Set(["docs:lifecycle"]);
  let fullQuick = false;

  for (const path of paths) {
    if (isDocumentation(path)) {
      continue;
    }

    if (path.startsWith("backend/")) {
      checks.add("backend:ruff-format");
      checks.add("backend:ruff-check");
      if (path.startsWith("backend/app/") || path === "backend/pyproject.toml") {
        checks.add("backend:pyright");
      }
      if (path.startsWith("backend/app/") && path.endsWith(".py")) {
        checks.add("comments:check");
        checks.add("review:check");
      }
      if (path === "backend/pyproject.toml") {
        checks.add("scripts:ruff-format");
        checks.add("scripts:ruff-check");
      }
      continue;
    }

    if (path === "scripts/run-cargo.mjs" || path === "scripts/prepare-desktop-check.mjs") {
      checks.add("desktop:check");
      checks.add("node-check:" + path);
      continue;
    }

    if (path.startsWith("scripts/") && path.endsWith(".py")) {
      checks.add("scripts:ruff-format");
      checks.add("scripts:ruff-check");
      continue;
    }

    if (path.startsWith("scripts/") && /\.(?:mjs|cjs|js)$/u.test(path)) {
      checks.add("node-check:" + path);
      continue;
    }

    if (path.startsWith("frontend/")) {
      checks.add("frontend:build");
      if (path.startsWith("frontend/src/")) {
        checks.add("comments:check");
      }
      continue;
    }

    if (
      path.startsWith("desktop/src-tauri/") ||
      path === "desktop/package.json"
    ) {
      checks.add("desktop:check");
      if (path.startsWith("desktop/src-tauri/src/")) {
        checks.add("comments:check");
      }
      continue;
    }

    // 根级依赖、工作区配置、未知路径或跨端共享脚本无法安全判断影响面，保守跑完整快速检查。
    fullQuick = true;
  }

  if (fullQuick) {
    return ["full:quick", "review:check"];
  }
  if (checks.has("node-check:scripts/check-doc-lifecycle.mjs")) {
    checks.add("docs:lifecycle:all");
  }
  return [...checks];
}

function run(label, command, args, { shell = false } = {}) {
  console.log("\n[precommit] " + label);
  const result = spawnSync(command, args, {
    cwd: repositoryRoot,
    env: process.env,
    shell,
    stdio: "inherit",
  });
  if (result.error) {
    console.error("[precommit] 无法启动检查：" + String(result.error));
    process.exit(1);
  }
  if (result.status !== 0) {
    process.exit(result.status ?? 1);
  }
}

function pythonExecutable() {
  const candidates = [
    join(repositoryRoot, "backend", ".venv", "Scripts", "python.exe"),
    join(repositoryRoot, "backend", ".venv", "bin", "python"),
  ];
  return candidates.find((candidate) => existsSync(candidate)) ?? "python";
}

function runNodeScript(script, args = []) {
  run(script, process.execPath, [join(repositoryRoot, "scripts", script), ...args]);
}

function pnpm(args) {
  run("pnpm " + args.join(" "), "corepack", ["pnpm", ...args], {
    shell: process.platform === "win32",
  });
}

const paths = explicitPaths.length > 0 ? explicitPaths : stagedPaths();
const checks = selectChecks(paths);

if (planOnly) {
  console.log(checks.length === 0 ? "(no checks)" : checks.join("\n"));
  process.exit(0);
}

if (checks.length === 0) {
  console.log("[precommit] 没有暂存改动，跳过检查。");
  process.exit(0);
}

const python = pythonExecutable();
for (const check of checks) {
  if (check === "full:quick") {
    pnpm(["quality:quick"]);
  } else if (check === "docs:lifecycle") {
    runNodeScript("check-doc-lifecycle.mjs");
  } else if (check === "docs:lifecycle:all") {
    runNodeScript("check-doc-lifecycle.mjs", ["--all"]);
  } else if (check === "comments:check") {
    runNodeScript("check-comments.mjs");
  } else if (check === "review:check") {
    runNodeScript("check-reverse-explanation.mjs");
  } else if (check.startsWith("node-check:")) {
    const path = check.slice("node-check:".length);
    if (existsSync(join(repositoryRoot, path))) {
      run("node --check " + path, process.execPath, ["--check", path]);
    }
  } else if (check === "backend:ruff-format") {
    run("Ruff 格式（backend）", python, ["-m", "ruff", "format", "--check", "backend"]);
  } else if (check === "backend:ruff-check") {
    run("Ruff 规则（backend）", python, ["-m", "ruff", "check", "backend"]);
  } else if (check === "backend:pyright") {
    run("Pyright（backend）", python, ["-m", "pyright", "--project", "backend"]);
  } else if (check === "scripts:ruff-format") {
    run("Ruff 格式（scripts）", python, [
      "-m",
      "ruff",
      "format",
      "--check",
      "--config",
      "backend/pyproject.toml",
      "scripts",
    ]);
  } else if (check === "scripts:ruff-check") {
    run("Ruff 规则（scripts）", python, [
      "-m",
      "ruff",
      "check",
      "--config",
      "backend/pyproject.toml",
      "scripts",
    ]);
  } else if (check === "frontend:build") {
    pnpm(["--dir", "frontend", "build"]);
  } else if (check === "desktop:check") {
    pnpm(["--dir", "desktop", "check"]);
  } else {
    console.error("[precommit] 未实现的检查：" + check);
    process.exit(1);
  }
}

console.log("\n[precommit] 所选检查全部通过：" + checks.join("、"));
