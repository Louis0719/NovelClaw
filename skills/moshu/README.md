# 墨枢 · Moshu

> 「让AI像人一样写网文，而不是像AI一样写网文。」

中文网文 AI 写作搭档，也是本仓库的日常写作主路径。它跑在 Codex（或兼容的技能目录）里，不是 `skills/NovelClaw/` 的 FastAPI 审阅工作台。内置网文去 AI 味体系 + 爆款逻辑 + 天命写作流。

当前技能版本：**2.2.2**，与 `codex-marketplace/plugins/moshu` 的 `SKILL.md` 一致。已发布的仓库 Release 仍是 **v0.3.1**（当时的 marketplace moshu 是 2.2.1）。

另有可选的成人向写作能力，默认关闭（规则见 `docs/adult-writing-guide.md`）。

## 功能

- **三流程写作体系**：立项 → 章节写作 → 自查
- **14 项去 AI 味检测**，另有 **7 维雷达**（节奏 / 词汇 / 句式 / 比喻 / 心理 / 细节 / 风格）。没有「9 维度淘汰制」清单
- **评审顺序**：好看 → 连续性与细纲 → 14 项 / 7 维 → 尺度。14 项和 7 维仍是去 AI 味标准，好看检查不替换它们
- **改写三档位**：minimal / standard / aggressive
- **记忆银行**：world_state.json + 伏笔追踪

## 安装

将 `skills/moshu/` 复制到你的 OpenClaw workspace skills 目录：

```bash
# 全局安装
cp -r skills/moshu ~/.openclaw/skills/

# 项目内安装
cp -r skills/moshu /path/to/project/.agents/skills/
```

重启 OpenClaw 后自动加载。

## 触发词

**主动触发：**
- "写小说"、"写网文"、"继续写第X章"
- "去AI味"、"自查第X章"、"帮我检查"
- "润色"、"改写"、"优化"

**被动触发：**
- 提到章节 / 大纲 / 角色 / 人设 / 爽点 / 虐点 / 钩子 / 世界观

## 文件结构

```
skills/moshu/
├── SKILL.md                    # 主技能文件（写作和评审都读这份）
├── docs/adult-writing-guide.md # 成人向产品规则，默认关闭
└── templates/                 # 配套模板
    ├── world_state.json.example
    ├── 角色档案.md.example
    └── 伏笔追踪.md.example
```

## 改写档位说明

| 档位 | 适用范围 |
|------|----------|
| minimal | 只替换高频词，不动句式 |
| standard | 替换全部 P0+P1 问题词，调整过渡词 |
| aggressive | 重写段落结构，调整句长分布，补充细节 |

## 版权

MIT License
