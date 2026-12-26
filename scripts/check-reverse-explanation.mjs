#!/usr/bin/env node

import { execFileSync } from "node:child_process";
import { existsSync } from "node:fs";
import { join, resolve } from "node:path";

const codePrefixes = ["backend/app/", "frontend/src/", "desktop/src-tauri/src/"];
const slicePrefix = "docs/development/slices/";
const gatePattern = /<!-- reverse-explanation-gate: passed (\d+)\/(\d+) -->/u;
const repositoryRoot = resolve(import.meta.dirname, "..");
const gitSafeDirectory = repositoryRoot.replaceAll("\\", "/");

function git(args, options = {}) {
  return execFileSync(
    "git",
    ["-c", "safe.directory=" + gitSafeDirectory, ...args],
    {
      cwd: repositoryRoot,
      encoding: "utf8",
      stdio: ["ignore", "pipe", "pipe"],
      ...options,
    },
  );
}

/** 读取 stage 中的文件路径。 */
function stagedPaths() {
  const output = git(["diff", "--cached", "--name-only", "-z"]);
  return output.split("\0").filter(Boolean);
}

/** 读取 stage 版本的文件内容，避免使用未暂存改动。 */
function stagedContent(path) {
  return git(["show", `:${path}`]);
}

function headContent(path) {
  try {
    return git(["show", `HEAD:${path}`]);
  } catch {
    return null;
  }
}

function pythonExecutable() {
  const windowsVenv = join(repositoryRoot, "backend", ".venv", "Scripts", "python.exe");
  if (existsSync(windowsVenv)) {
    return windowsVenv;
  }
  return process.env.PYTHON ?? "python3";
}

function astFingerprint(source) {
  const program = [
    "import ast, json, sys",
    "tree = ast.parse(sys.stdin.buffer.read())",
    "print(json.dumps(ast.dump(tree, include_attributes=False), ensure_ascii=False))",
  ].join("; ");
  return execFileSync(pythonExecutable(), ["-c", program], {
    cwd: repositoryRoot,
    input: source,
    encoding: "utf8",
    stdio: ["pipe", "pipe", "pipe"],
  }).trim();
}

/** Ruff 格式化只改变语法树位置和冗余括号时不要求业务切片的反向解释。 */
function isFormattingOnlyPython(path) {
  if (!path.endsWith(".py")) {
    return false;
  }
  const before = headContent(path);
  if (before === null) {
    return false;
  }
  try {
    return astFingerprint(before) === astFingerprint(stagedContent(path));
  } catch (error) {
    if (process.env.DEBUG_REVERSE_GATE === "1") {
      console.error("Python格式等价检查失败：" + String(error));
    }
    return false;
  }
}

const paths = stagedPaths();
const applicationCodePaths = paths.filter((path) =>
  codePrefixes.some((prefix) => path.startsWith(prefix)),
);
if (applicationCodePaths.length === 0) {
  process.exit(0);
}

const behaviorCodePaths = applicationCodePaths.filter(
  (path) => !isFormattingOnlyPython(path),
);
if (behaviorCodePaths.length === 0) {
  console.log("反向解释门禁通过：仅Python格式变化，语法树完全相同。");
  process.exit(0);
}

const slicePaths = paths.filter(
  (path) =>
    path.startsWith(slicePrefix) &&
    path.endsWith(".md") &&
    !path.endsWith("/TEMPLATE.md"),
);
const passedSlices = [];
for (const path of slicePaths) {
  const content = stagedContent(path);
  if (!content.includes("- 状态：已完成")) {
    continue;
  }
  const match = content.match(gatePattern);
  if (match === null) {
    continue;
  }
  const passed = Number(match[1]);
  const total = Number(match[2]);
  if (total >= 3 && passed === total) {
    passedSlices.push(path);
  }
}

if (passedSlices.length === 0) {
  console.error(
    "反向解释门禁未通过：提交业务代码时必须同时提交一个“已完成”切片，并记录至少 3 道已全部通过的反向解释。",
  );
  console.error("记录格式：<!-- reverse-explanation-gate: passed N/N -->");
  process.exit(1);
}

console.log(`反向解释门禁通过：${passedSlices.join(", ")}`);
