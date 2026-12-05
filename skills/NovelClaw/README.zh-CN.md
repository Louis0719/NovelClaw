# NovelClaw 审阅工作台

<div align="center">

**中文长篇网文 · 本地 FastAPI 长篇审阅工作台**

> 「让百万字小说，从第一章到完本，人设一致、伏笔不丢、机器腔归零。」

![Python 3.10+](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Long--Form%20Review-009688?style=flat-square&logo=fastapi&logoColor=white)
![Scope](https://img.shields.io/badge/Scope-Long--Form%20Fiction-F97316?style=flat-square)
![Mode](https://img.shields.io/badge/Mode-Chapter%20Control%20%26%20Memory-0f766e?style=flat-square)
[![License: MIT](https://img.shields.io/badge/License-MIT-DC2626.svg?style=flat-square)](LICENSE)
[![Release](https://img.shields.io/badge/version-v0.3.1-059669.svg?style=flat-square)](https://github.com/Louis0719/NovelClaw/releases)

[🇬🇧 English README](README.md) ·
[快速开始](#快速开始) ·
[核心能力](#核心能力) ·
[架构](#架构) ·
[路线图](#路线图)

</div>

---

## 这是什么？

这个目录是本地 **FastAPI 长篇审阅工作台**。日常写作主路径是 Codex 插件「墨枢」（`codex-marketplace/plugins/moshu`）。工作台和 Codex 墨枢不是同一个运行时。工作台把长篇审阅组织成：

- 📝 **持续会话** — 章节之间保持上下文，不丢设定
- 🧠 **记忆银行** — 角色关系、世界观、伏笔随章节自动积累
- 🔍 **可检查输出** — 每章生成内容可审阅、可修改、可回退
- 🤖 **9 角色 Agent 协作** — 写手 / 评审 / 角色 / 世界 / 情节 / 检索 / 评估 / 构思 各司其职，杜绝"自评自写"

## 痛点 → 方案

| 写百万字必踩的坑 | 审阅工作台怎么查 |
|---|---|
| AI 写的"机写味"被编辑一眼识破 | 工作台用 Evaluator / Judge 看稿。Codex 墨枢另有 14 项检测和 7 维雷达，不在这个进程里跑 |
| 写到 30 万字人设 OOC、世界观崩了 | 记忆银行（Memory Bank）跨章节追踪 |
| 埋了 15 条伏笔，结局忘了 10 条 | Storyboard 可视化所有线索，已收/未收一眼看清 |
| 每次续写都要复述前情 | Session 上下文自动继承 |
| 不知道均订卡在哪 | 内嵌番茄/七猫爆款逻辑，逐章评审打分 |

## 核心能力

### ✍️ 章节级写作控制
- 逐章生成，可审阅后再确认
- Session 上下文跨章节保留
- 章节进度实时监控（`progress.log`）
- 生成内容可编辑、可回退

### 🧠 记忆银行（Memory Bank）
- 角色设定自动追踪（性格变化、外貌、关系）
- 世界观规则持久存储
- 章节摘要自动积累
- 记忆快照可导出、可复用

### 🔍 审阅信号
- Evaluator 看连贯、新颖、逻辑、节奏、情绪
- Judge 在两份候选接近时看相关性、连贯、共情、惊喜、创意、复杂度
- 这里没有「9 维度淘汰制」清单

### 📊 和 Codex 墨枢的差别
- 墨枢的清单是 14 项检测 + 7 维雷达（节奏 / 词汇 / 句式 / 比喻 / 心理 / 细节 / 风格）
- 那份清单属于 Codex 插件，不是本工作台的淘汰表
- 逐章查看、记忆和故事板仍然在这个本地进程里

## 9 个 Agent 角色

| Agent | 职责 |
|---|---|
| `writer_agent` | 章节正文写作 |
| `character_agent` | 角色设定与人设一致性 |
| `world_agent` | 世界观规则与设定一致性 |
| `plot_agent` | 情节线索管理与伏笔追踪 |
| `judge_agent` | 六维度评分裁判（相关性/连贯/共情/惊喜/创意/复杂度）|
| `evaluator_agent` | 多维度评估打分 |
| `retrieval_agent` | 上下文检索（RAG） |
| `idea_copilot_agent` | 创意构思辅助 |
| `base_agent` | Agent 基类与共享能力 |

## 快速开始

<details open>
<summary><b>🐳 Docker 部署（审阅工作台）</b></summary>

**Windows：**
```batch
docker-start.bat
```

**Linux/Mac：**
```bash
chmod +x docker-start.sh
./docker-start.sh
```

🌐 访问地址：
```text
公开入口   http://localhost:8010/select-mode
MultiAgent http://localhost:8011/dashboard
审阅工作台 http://localhost:8012/dashboard
```

</details>

<details>
<summary><b>💻 Windows 一键启动</b></summary>

```powershell
.\START_LOCAL.bat
```

访问：`http://127.0.0.1:8012/dashboard`

</details>

> 📖 **完整操作手册**：Docker 详细配置、`.env` 设置、API Token、Claw Mode 分步教程见 [README.md](README.md)（英文版）。

## 架构

```
┌─────────────────────────────────────────────┐
│  Portal (8010) — 公开入口，分发到工作区       │
└─────────────┬───────────────────────────────┘
              │
   ┌──────────┼──────────┐
   ▼          ▼          ▼
┌────────┐ ┌─────────┐ ┌────────────┐
│MultiAg.│ │NovelClaw│ │ Auth Portal│
│ (8011) │ │ (8012)  │ │            │
│ 构思   │ │ 长篇审阅│ │            │
└────────┘ └────┬────┘ └────────────┘
               │
      ┌────────┴────────┐
      ▼                 ▼
 ┌─────────┐      ┌──────────┐
 │ 9 Agents│      │ Memory   │
 │ 协同    │      │ Bank     │
 └─────────┘      └──────────┘
```

## 路线图

- [x] **v0.3.1** — Moshu 成本控制（Haiku 打分模式，降本 90%；marketplace moshu 2.2.1）
- [x] **v0.3.0** — Moshu 去 AI 味升级（5 大新能力 + 全量 bug 修复）
- [x] **v0.2.1** — Codex 安装文档补坑
- [x] **v0.2.0** — Codex Plugin 兼容首发（moshu / novel-reader / tianming 三插件）
- [ ] **v1.0** — 番茄/七猫平台数据对接，爆款榜实时分析
- [ ] **v1.1** — 多人协作模式（工作室版）

## 文档索引

- 🇬🇧 [README.md](README.md) — 完整英文文档 + Claw Mode 操作手册
- 📦 [Releases](https://github.com/Louis0719/NovelClaw/releases) — 版本发布记录
- ⚖️ [MIT License](LICENSE)（本工作台）。仓库里的天命协议仍是 CC BY-NC-SA 4.0，作者子夜。

---

<div align="center">

**日常写作在 Codex 墨枢。这个工作台负责长篇审阅。**

<sub>Made with 🖌️ by Louis · NovelClaw</sub>

</div>