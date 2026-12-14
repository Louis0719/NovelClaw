# 墨枢 · Moshu

> 「让AI像人一样写网文，而不是像AI一样写网文。」

## 简介

墨枢（mòshū）是中文网文爆款写作的多Agent协同系统，专注于番茄/七猫/17K等平台的爆款方法论与去AI味润色。

版本 **2.2.2**。已发布的仓库 Release 仍是 v0.3.1（当时的本插件是 2.2.1）。隐私说明：[PRIVACY.md](https://github.com/Louis0719/NovelClaw/blob/main/PRIVACY.md)。

另有可选的成人向写作能力，默认关闭。

## 能力清单

- 🏗️ **多Agent协同**：建筑师/写手/验证/审计四角色分离
- 📖 **爆款方法论**：30字卖点 + 200字故事核 + 五幕大纲
- 🚫 **去AI味检测**：14 项检测（Codex 墨枢技能里的清单）
- 📊 **评审打分**：先看好看（场景卡、对白、章末），再看连续性和细纲，再跑 14 项检测和 7 维雷达（节奏 / 词汇 / 句式 / 比喻 / 心理 / 细节 / 风格），最后看尺度。14 项和 7 维仍是去 AI 味标准。没有「9 维度淘汰制」清单
- 🧠 **记忆感知**：章节上下文自动继承，角色关系全局一致

## 安装

> **前置条件**：`codex --version` ≥ 0.142.5

```bash
# 1. 添加 NovelClaw marketplace
codex plugin marketplace add https://github.com/Louis0719/NovelClaw --sparse codex-marketplace

# 2. 安装墨枢
codex plugin add moshu@novelclaw-marketplace
```

## 触发条件

**主动触发：** "写小说"、"继续写第X章"、"去AI味"、"评审"、"润色"
**被动触发：** 提到章节/大纲/角色/人设/爽点/钩子/世界观

## 反馈

- GitHub: https://github.com/Louis0719/NovelClaw/issues
- 作者: Louis / 来财

## License

MIT