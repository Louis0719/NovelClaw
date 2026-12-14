<div align="center">

# 墨枢 · NovelClaw

**中文网文爆款写作 · 多 Agent 协同系统**

> 「让 AI 像人一样写网文，而不是像 AI 一样写网文。」

[![License: MIT](https://img.shields.io/badge/License-MIT-DC2626.svg?style=flat-square)](LICENSE)
[![Codex](https://img.shields.io/badge/Codex-Plugin%20Ready-7C3AED.svg?style=flat-square)](codex-marketplace/README.md)
[![Version](https://img.shields.io/badge/version-v0.3.1-059669.svg?style=flat-square)](https://github.com/Louis0719/NovelClaw/releases)
![Codex CLI](https://img.shields.io/badge/Codex%20CLI-%3E%3D0.142.5-blue.svg?style=flat-square)

</div>

<p align="center">
  <img src="assets/hero-banner.jpg" alt="墨枢 Hero" width="100%"/>
</p>

## ✨ 为什么用墨枢？

**番茄/七猫/17K 爆款逻辑内嵌**，让 AI 写作不再是"凑字数"。

- 🏗️ **多 Agent 协同**：建筑师 / 写手 / 验证 / 审计 四角色分离，杜绝"自评自写"
- 📖 **爆款方法论**：30 字卖点 + 200 字故事核 + 五幕大纲，结构化开书
- 🚫 **去 AI 味**：墨枢 14 项检测，加上 7 维雷达（节奏 / 词汇 / 句式 / 比喻 / 心理 / 细节 / 风格）
- 📊 **评审**：先看好看不好看，再看连续性和细纲，再跑 14 项和 7 维，最后看尺度。去 AI 味的标准仍是这 14 项和 7 维。本地工作台的审阅是 Evaluator 与 Judge，没有一份名叫「9 维度淘汰制」的清单
- 🧠 **记忆感知**：章节上下文自动继承，角色关系全局一致
- 🔌 **Codex 兼容**：一行命令装进 OpenAI Codex CLI

---

## 两条运行时

日常写作的主路径是 **Codex 墨枢**（下面的方式 A）。`skills/NovelClaw/` 里的本地 FastAPI 工作台只做长篇审阅（章节、故事板、记忆）。它不是 Codex 墨枢，两者不是同一个运行时。

`skills/avoid-ai-writing/`、`skills/writing-style/`、`skills/shuorenhua/`、`skills/novel-studio/`、`skills/tianming-enhanced/` 都不完整，不是日常写作主路径。

## 🚀 快速开始

> **前置条件**：[Codex CLI](https://github.com/openai/codex) **≥ 0.142.5**
> ```bash
> codex --version   # 检查版本，低于 0.142.5 请先 `codex update`
> ```

### 方式 A：Codex CLI 安装（推荐）

```bash
# 1. 添加 NovelClaw Marketplace
codex plugin marketplace add https://github.com/Louis0719/NovelClaw --sparse codex-marketplace

# 2. 安装墨枢
codex plugin add moshu@novelclaw-marketplace

# 3. 验证安装
codex plugin list   # 应看到 moshu@novelclaw-marketplace installed: true
```

### 方式 B：本地克隆

```bash
git clone https://github.com/Louis0719/NovelClaw.git
cd NovelClaw
# skills/moshu/SKILL.md 与 marketplace 插件同为 moshu 2.2.2
```

---

## ❓ 常见问题（FAQ）

**Q1: `--sparse codex-marketplace` 是什么意思？**
A: 只拉取 `codex-marketplace/` 子目录，避免下载整个仓库历史。**必须使用这个路径**，否则会下载到错误的目录。

**Q2: 安装时报 `unknown variant NONE` 错误？**
A: 这是 authPolicy 字段错误，请确保 `marketplace.json` 里使用 `"ON_INSTALL"` 或 `"ON_USE"`，不要用 `NONE`。（v0.2.1 已修复）

**Q3: novel-reader 装完后报错找不到 playwright？**
A: 这是必需的 Python 依赖。装完 Codex 插件后还需：
```bash
pip install playwright
playwright install chromium
```

**Q4: 怎么升级已经装上的插件？**
A: `codex plugin upgrade moshu@novelclaw-marketplace`，或 `codex plugin marketplace upgrade novelclaw-marketplace`。当前仓库里的 moshu 技能是 **2.2.2**。已发布的 GitHub Release 仍是 **v0.3.1**，当时带的是 moshu 2.2.1（novel-reader 与 tianming 仍是 1.0.0）。v0.2.1 修过 `marketplace.json` 的 authPolicy，字段只能是 `ON_INSTALL` 或 `ON_USE`。

**Q5: 装好后怎么在 Codex 里调用？**
A: 在 Codex 对话里说 "写小说"、"去AI味"、"评审" 等，墨枢会自动触发。

---

## 📦 插件生态（3 个 Codex 插件）

| 插件 | 简介 | 类别 |
|------|------|------|
| **🖌️ moshu** v2.2.2 | 中文网文爆款写作 AI 搭档 | Writing |
| **📖 novel-reader** v1.0.0 | 17K 等平台网文内容抓取与清洗 | Productivity |
| **🌌 tianming-novel-system** v1.0.0 | 天命协议（子夜，CC BY-NC-SA 4.0，随插件安装） | Writing |

---

<p align="center">
  <img src="assets/codex-bg.jpg" alt="Codex" width="100%"/>
</p>

## 🎯 核心能力

### 🖌️ 墨枢 Moshu v2.2.2

**触发条件**

- 主动：`写小说` / `继续写第X章` / `去AI味` / `评审` / `润色`
- 被动：提到 章节 / 大纲 / 角色 / 人设 / 爽点 / 钩子 / 世界观

**能力清单**

| 模块 | 功能 |
|------|------|
| 立项 | 30字卖点 + 200字故事核 + 五幕大纲 |
| 章节 | 章节启动 → 依赖图谱 → packet-first 单章写作 |
| 评审 | 先看好看（场景卡、对白、章末），再看连续性与细纲，再跑 14 项检测 + 7 维雷达，最后看尺度。14 项和 7 维仍是去 AI 味标准。没有「9 维度淘汰制」清单 |
| 润色 | 14 项 AI 味检测 + 自动改写 |
| 记忆 | 章节上下文继承 + 角色关系图 |
| 风格 | 风格库采样 + 人物命名体系 |
| 成本 | Haiku 默认打分；长章节和 aggressive 改写用 Sonnet（自 v2.2.1 起，随 Release v0.3.1） |

### 📖 Novel Reader v1.0.0

- Playwright 驱动 17K 主力站 + 备用平台
- 目录抓取 + 章节阅读 + 内容清洗
- 实现脚本随插件安装：`codex-marketplace/plugins/novel-reader/skills/novel-reader/novel_reader.py`

### 🌌 天命 Tianming Novel System v1.0.0

插件包版本仍是 1.0.0。协议正文来自 [zy-zmc/tianming-skill](https://github.com/zy-zmc/tianming-skill) `main`（`6a0fdd071f768b5e0dbf6a8ac3f7c1e8b3ff120f`），作者 **子夜**，许可 **CC BY-NC-SA 4.0**。两份原文拷贝：

- `skills/tianming-novel-system/`
- `codex-marketplace/plugins/tianming-novel-system/skills/tianming-novel-system/`

- **指令**：天命：大纲 → 规划 → 目录 → 草案 → 正文 → 体检 → 存档
- 已随包带上的上游路径：`SKILL.md`、`core/`、`codex/`、`protocols/`、`aesthetic/`、`constants/`、`kb-templates/`、`examples/`、`scripts/`，以及 `【角色定义+创作规范】组合提示词/`、`作者（子夜）个人蒸馏.skill`
- 用户项目里的 5 个文件仍由用户自备：《世界基石》《世界观规则》《角色档案》《档案事件》《文风样本》。`kb-templates/` 和 `examples/mini-volume/` 是模板和样例
- 上游没有 `review.md`、`adapt.md`、`platform-standards.md`、`compliance.md`，本仓库没有补写。`skills/tianming-enhanced/` 仍然只有说明，不是主路径

---

## 🛠️ 开发者

### 本地测试 Codex 插件

```bash
# 1. 添加本地 marketplace
codex plugin marketplace add ./codex-marketplace

# 2. 查看可用插件
codex plugin list --available

# 3. 安装测试
codex plugin add moshu@novelclaw-marketplace
```

### 添加新插件

```text
codex-marketplace/
├── .agents/plugins/marketplace.json     # 顶层清单
└── plugins/
    └── your-plugin/
        ├── .codex-plugin/plugin.json   # 插件元数据
        ├── pyproject.toml
        ├── README.md
        ├── assets/{icon,logo}.jpg
        └── skills/your-plugin/SKILL.md
```

---

## 📊 项目指标

| 维度 | 数值 |
|------|------|
| 仓库 Release | v0.3.1 |
| moshu 插件 | 2.2.2 |
| novel-reader / tianming 插件 | 1.0.0 / 1.0.0 |
| 核心能力 | 19 项已就位 |
| Codex 插件 | 3 个（仅本仓库 self-hosted marketplace） |
| License | 仓库 MIT；天命协议 CC BY-NC-SA 4.0（子夜） |

---

## 📜 License

仓库整体是 [MIT](LICENSE) © [Louis / 来财](https://github.com/Louis0719)。根目录 `LICENSE` 没有改。

**天命**技能树不是 MIT。`skills/tianming-novel-system/` 和 Codex 插件里的同名技能目录，是上游 [tianming-skill](https://github.com/zy-zmc/tianming-skill) 的原文拷贝，许可为 **CC BY-NC-SA 4.0**，作者 **子夜**。两处都保留上游 `LICENSE`、版权声明和署名，没有把协议改成 MIT。插件清单 `.codex-plugin/plugin.json` 的 `license` 是 `CC-BY-NC-SA-4.0`。marketplace 清单本身仍是 MIT，这份 MIT 不覆盖天命协议文件。

- [PRIVACY.md](PRIVACY.md)
- [CHANGELOG.md](CHANGELOG.md)

---

<p align="center">
  <sub>🌌 墨枢 NovelClaw · 中文网文写作的未来，从这里开始</sub>
</p>