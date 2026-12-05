# 天命 · Tianming Novel System

> 这是 NovelClaw 的打包说明。协议正文在 `skills/tianming-novel-system/`，与上游原文一致。本文件不改写那些协议。

## 这是什么

Codex 插件 `tianming-novel-system`。插件包版本仍是 **1.0.0**。上游 `SKILL.md` 前言里的 `version: 2.0.0` 是原文件字段，原样保留，没有把它当成一次 NovelClaw 发版。

协议来自 [zy-zmc/tianming-skill](https://github.com/zy-zmc/tianming-skill) 默认分支 `main`，提交 `6a0fdd071f768b5e0dbf6a8ac3f7c1e8b3ff120f`。作者是 **子夜**。

同一份文件也在仓库 `skills/tianming-novel-system/`。两处内容一致。

日常网文写作的主路径是 Codex 插件「墨枢」，不是本插件，也不是 `skills/NovelClaw/` 里的 FastAPI 进程。本插件只装载天命协议。本地 FastAPI 工作台只做长篇审阅，和 Codex 不是同一个运行时。

## 随插件安装的协议

`skills/tianming-novel-system/` 是完整上游树，包括：

- `SKILL.md`、`README.md`、`LICENSE`
- `core/`、`codex/`、`protocols/`、`aesthetic/`、`constants/`、`kb-templates/`
- `examples/`（含 `examples/mini-volume/` 的说明和五份样例）
- `scripts/`
- `【角色定义+创作规范】组合提示词/`
- `作者（子夜）个人蒸馏.skill`

上游没有这些文件，所以没有写进本插件，也没有补进 `skills/tianming-enhanced/`：`review.md`、`adapt.md`、`platform-standards.md`、`compliance.md`。

插件根目录另有 NovelClaw 的打包文件：本 README、`.codex-plugin/plugin.json`、`pyproject.toml`、`assets/`。这些不是上游协议正文。

用户自己的小说项目仍然要准备五份知识库：《世界基石》《世界观规则》《角色档案》《档案事件》《文风样本》。`kb-templates/` 和 `examples/mini-volume/` 是模板和样例，不代替用户的项目文件。

## 安装

> **前置条件**：`codex --version` ≥ 0.142.5

```bash
# 1. 添加 NovelClaw marketplace
codex plugin marketplace add https://github.com/Louis0719/NovelClaw --sparse codex-marketplace

# 2. 安装天命系统
codex plugin add tianming-novel-system@novelclaw-marketplace
```

## 触发指令

以技能目录里的 `SKILL.md` 为准。

精确指令：`天命：大纲` / `天命：规划` / `天命：目录` / `天命：草案` / `天命：正文` / `天命：体检` / `天命：存档`

## License

本插件里的技能树是 **CC BY-NC-SA 4.0**，作者 **子夜**。`skills/tianming-novel-system/LICENSE` 与上游相同，版权声明和署名都保留，没有改成 MIT。`plugin.json` 的 `license` 是 `CC-BY-NC-SA-4.0`。

NovelClaw 仓库整体仍是 MIT。根目录 `LICENSE` 和 marketplace 清单的 MIT 不覆盖这套天命协议文件。
