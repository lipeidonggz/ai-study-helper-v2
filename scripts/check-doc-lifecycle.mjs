#!/usr/bin/env node

import { execFileSync } from "node:child_process";
import { readFileSync, readdirSync } from "node:fs";
import { join, resolve } from "node:path";

const root = resolve(import.meta.dirname, "..");
const checkAll = process.argv.includes("--all");
const designRoot = join(root, "docs", "design");
const experimentsRoot = join(root, "docs", "development", "experiments");
const readmePath = "docs/README.md";
const templateName = "TEMPLATE.md";

// 这些文件是在门禁建立前已经存在的版本化文件名；不得为新增设计增加同类例外。
const grandfatheredDesignNames = new Set([
  "18.2-知识编译claim合理性评价方法论v1.0初稿.md",
]);
const retiredDesignNames = new Set([
  "18.5-阶段三语义单元派生与递归调用设计初稿.md",
  "18.6-阶段四派生语义单元校对设计初稿.md",
]);

const copiedVersionPattern =
  /(?:^|[-_. ])v\d+(?:\.\d+)*(?=[-_. ]|$)|最终|终稿|新版|最新版|(?<![a-z])final(?![a-z])|(?<![a-z])copy(?![a-z])|副本/iu;
const knowledgeDesignPattern = /^(?:17-|18(?:\.\d+)?-).+\.md$/u;
const experimentDateNamePattern = /^\d{4}-\d{2}-\d{2}-.+\.md$/u;
const designLinkPattern = /design\/([^)\s]+\.md)/gu;

const errors = [];

function git(args) {
  // 允许在目录所有者与当前账户不同的 Windows 工作区运行钩子和 CI。
  return execFileSync(
    "git",
    ["-c", "safe.directory=" + root.replaceAll("\\", "/"), ...args],
    {
      cwd: root,
      encoding: "utf8",
      stdio: ["ignore", "pipe", "pipe"],
    },
  );
}

function readWorking(relativePath) {
  return readFileSync(join(root, relativePath), "utf8");
}

function readStaged(relativePath) {
  return git(["show", ":" + relativePath]);
}

function readHead(relativePath) {
  return git(["show", "HEAD:" + relativePath]);
}

function heading(content) {
  return content.split(/\r?\n/u, 1)[0] ?? "";
}

function versionInHeading(content) {
  const match = heading(content).match(/(?<![a-z])v(\d+(?:\.\d+)*)/iu);
  return match === null ? null : match[0].toLowerCase();
}

function onlyReferencesChanged(before, after) {
  const normalizeReferences = (content) =>
    content
      .replace(/\[[^\]]+\]\([^)]+\)/gu, "[link]")
      .replace(/v\d+(?:\.\d+)*/giu, "v<version>");
  return normalizeReferences(before) === normalizeReferences(after);
}

function parseStagedChanges() {
  const tokens = git([
    "diff",
    "--cached",
    "--name-status",
    "--no-renames",
    "-z",
  ])
    .split("\0")
    .filter(Boolean);
  const changes = [];
  for (let index = 0; index + 1 < tokens.length; index += 2) {
    changes.push({ status: tokens[index][0], path: tokens[index + 1] });
  }
  return changes;
}

function workingDesignFiles() {
  return readdirSync(designRoot, { withFileTypes: true })
    .filter((entry) => entry.isFile() && entry.name.endsWith(".md"))
    .map((entry) => entry.name)
    .sort();
}

function workingExperimentFiles() {
  return readdirSync(experimentsRoot, { withFileTypes: true })
    .filter((entry) => entry.isFile())
    .map((entry) => entry.name)
    .sort();
}

function indexedDesignNames(readmeContent) {
  const names = new Set();
  for (const match of readmeContent.matchAll(designLinkPattern)) {
    names.add(decodeURIComponent(match[1]));
  }
  return names;
}

function fail(path, message) {
  errors.push(path + "：" + message);
}

function checkDesignFile(path, content, readmeNames) {
  const name = path.slice("docs/design/".length);
  if (
    copiedVersionPattern.test(name) &&
    !grandfatheredDesignNames.has(name)
  ) {
    fail(
      path,
      "现行设计不得用 v2／final／终稿等文件名保存新版本；请原地修改并在标题递增版本号",
    );
  }
  if (knowledgeDesignPattern.test(name) && versionInHeading(content) === null) {
    fail(path, "知识编译及后续阶段设计的首行标题必须包含 vX.Y 版本号");
  }
  if (!readmeNames.has(name)) {
    fail(path, "设计文档未登记在 docs/README.md 的现行设计中");
  }
}

function checkNewExperiment(path, content) {
  const name = path.slice("docs/development/experiments/".length);
  if (name === templateName) {
    return;
  }
  if (name.endsWith(".jsonl")) {
    if (!/(?:金标准|acceptable-results)/u.test(name)) {
      fail(path, "实验目录只允许明确命名的金标准 JSONL；原始 JSONL 输出应放数据目录");
    }
    return;
  }
  if (!name.endsWith(".md")) {
    fail(path, "实验目录不允许提交原始数据或二进制文件；只提交 Markdown 记录或金标准 JSONL");
    return;
  }
  if (!experimentDateNamePattern.test(name)) {
    fail(path, "实验记录文件名必须是 YYYY-MM-DD-短描述.md");
  }
  if (!/^# .+\S/u.test(heading(content))) {
    fail(path, "实验记录必须以一级标题说明主题");
  }
  if (!content.includes("- 状态：")) {
    fail(path, "新增实验记录必须写明 - 状态：进行中／已完成／已停止及说明");
  }
  if (!content.includes("- 关联设计：")) {
    fail(path, "新增实验记录必须用 - 关联设计：关联上位设计或阶段文档");
  }
  if (!content.includes("- 权威输入：")) {
    fail(path, "新增实验记录必须用 - 权威输入：说明提示词、金标准、代码或数据身份");
  }
  if (!content.includes("## 结论与去向")) {
    fail(path, "新增实验记录必须保留“## 结论与去向”，同时汇总同题版本与多次运行");
  }
}

function checkStaged() {
  const changes = parseStagedChanges();
  if (changes.length === 0) {
    return;
  }
  const readmeContent = readStaged(readmePath);
  const readmeNames = indexedDesignNames(readmeContent);

  for (const change of changes) {
    const path = change.path;
    if (path.startsWith("docs/design/") && path.endsWith(".md")) {
      if (change.status === "D") {
        if (retiredDesignNames.has(path.slice("docs/design/".length))) {
          continue;
        }
        fail(path, "不得删除或移动现行设计路径；停用或改编号须负责人明确决定");
        continue;
      }
      const stagedContent = readStaged(path);
      checkDesignFile(path, stagedContent, readmeNames);
      if (
        change.status === "M" &&
        knowledgeDesignPattern.test(path.slice("docs/design/".length))
      ) {
        const oldVersion = versionInHeading(readHead(path));
        const newVersion = versionInHeading(stagedContent);
        const oldContent = readHead(path);
        if (
          oldVersion !== null &&
          oldVersion === newVersion &&
          !onlyReferencesChanged(oldContent, stagedContent)
        ) {
          fail(
            path,
            "实质修改知识编译或阶段设计必须递增首行标题版本号（原版本 " +
              oldVersion +
              "）",
          );
        }
      }
      continue;
    }
    if (
      change.status === "A" &&
      path.startsWith("docs/development/experiments/")
    ) {
      const stagedContent = readStaged(path);
      checkNewExperiment(path, stagedContent);
    }
  }
}

function checkAllFiles() {
  const readmeNames = indexedDesignNames(readWorking(readmePath));
  for (const name of workingDesignFiles()) {
    const path = "docs/design/" + name;
    checkDesignFile(path, readWorking(path), readmeNames);
  }
  for (const name of workingExperimentFiles()) {
    const path = "docs/development/experiments/" + name;
    if (name === templateName) {
      continue;
    }
    if (name.endsWith(".jsonl")) {
      if (!/(?:金标准|acceptable-results)/u.test(name)) {
        fail(path, "实验目录只允许明确命名的金标准 JSONL");
      }
      continue;
    }
    if (!name.endsWith(".md")) {
      fail(path, "实验目录只允许 Markdown 记录或金标准 JSONL");
    }
  }
}

try {
  if (checkAll) {
    checkAllFiles();
  } else {
    checkStaged();
  }
} catch (error) {
  console.error("文档生命周期门禁无法完成：" + String(error));
  process.exit(1);
}

if (errors.length > 0) {
  console.error("文档生命周期门禁未通过：");
  for (const error of errors) {
    console.error("- " + error);
  }
  console.error("规则见 AGENTS.md《知识编译文档与实验的 Git 版本管理》。");
  process.exit(1);
}

console.log(
  checkAll
    ? "文档生命周期检查通过（全库）。"
    : "文档生命周期检查通过（暂存区）。",
);
