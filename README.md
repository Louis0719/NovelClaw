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
- 🚫 **去 AI 味**：20 项检测标准，自动识别并改写"机器腔"
- 📊 **评审打分**：9 维度淘汰制 + 7 维度雷达图，每章可量化
- 🧠 **记忆感知**：章节上下文自动继承，角色关系全局一致
- 🔌 **Codex 兼容**：一行命令装进 OpenAI Codex CLI

---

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
# skills/moshu/SKILL.md 与 marketplace 插件同为 moshu 2.2.1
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
A: `codex plugin upgrade moshu@novelclaw-marketplace`，或 `codex plugin marketplace upgrade novelclaw-marketplace`。当前 GitHub Release 是 **v0.3.1**，marketplace 里的 moshu 是 **2.2.1**（novel-reader 与 tianming 仍是 1.0.0）。v0.2.1 修过 `marketplace.json` 的 authPolicy，字段只能是 `ON_INSTALL` 或 `ON_USE`。

**Q5: 装好后怎么在 Codex 里调用？**
A: 在 Codex 对话里说 "写小说"、"去AI味"、"评审" 等，墨枢会自动触发。

---

## 📦 插件生态（3 个 Codex 插件）

| 插件 | 简介 | 类别 |
|------|------|------|
| **🖌️ moshu** v2.2.1 | 中文网文爆款写作 AI 搭档 | Writing |
| **📖 novel-reader** v1.0.0 | 17K 等平台网文内容抓取与清洗 | Productivity |
| **🌌 tianming-novel-system** v1.0.0 | 长篇小说指令入口（知识库文件由用户自备） | Writing |

---

<p align="center">
  <img src="assets/codex-bg.jpg" alt="Codex" width="100%"/>
</p>

## 🎯 核心能力

### 🖌️ 墨枢 Moshu v2.2.1

**触发条件**

- 主动：`写小说` / `继续写第X章` / `去AI味` / `评审` / `润色`
- 被动：提到 章节 / 大纲 / 角色 / 人设 / 爽点 / 钩子 / 世界观

**能力清单**

| 模块 | 功能 |
|------|------|
| 立项 | 30字卖点 + 200字故事核 + 五幕大纲 |
| 章节 | 章节启动 → 依赖图谱 → packet-first 单章写作 |
| 评审 | 9维度淘汰制 + 7维度雷达图 |
| 润色 | 20项 AI 味检测 + 自动改写 |
| 记忆 | 章节上下文继承 + 角色关系图 |
| 风格 | 风格库采样 + 人物命名体系 |
| 成本 | Haiku 默认打分；长章节和 aggressive 改写用 Sonnet（v2.2.1，随 Release v0.3.1） |

### 📖 Novel Reader v1.0.0

- Playwright 驱动 17K 主力站 + 备用平台
- 目录抓取 + 章节阅读 + 内容清洗
- 实现脚本随插件安装：`codex-marketplace/plugins/novel-reader/skills/novel-reader/novel_reader.py`

### 🌌 天命 Tianming Novel System v1.0.0

- **指令**：天命：大纲 → 规划 → 目录 → 草案 → 正文 → 体检 → 存档
- **用户项目里的 5 个文件**：《世界基石》《世界观规则》《角色档案》《档案事件》《文风样本》（插件不附带这些正文）
- 协议目录 `core/`、`codex/`、`protocols/`、`kb-templates/` 等不在本仓库，插件技能不会要求加载它们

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
| moshu 插件 | 2.2.1 |
| novel-reader / tianming 插件 | 1.0.0 / 1.0.0 |
| 核心能力 | 19 项已就位 |
| Codex 插件 | 3 个（仅本仓库 self-hosted marketplace） |
| License | MIT |

---

## 📜 License

MIT © [Louis / 来财](https://github.com/Louis0719)

- [PRIVACY.md](PRIVACY.md)
- [CHANGELOG.md](CHANGELOG.md)

---

<p align="center">
  <sub>🌌 墨枢 NovelClaw · 中文网文写作的未来，从这里开始</sub>
</p>