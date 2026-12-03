---
name: tianming-novel-system
description: |
  「天命」长篇小说协同创作入口。当用户说「写小说」「写书」「创作小说」「开始写作」
  「帮我写章节」「写第X章」「写大纲」「生成目录」「写正文」「开始正文」
  「检查知识库」「小说体检」「更新存档」，或需要对照用户自己的知识库
  检查跨章节设定、伏笔、节奏和文风时使用。
  精确指令：「天命：大纲」「天命：规划」「天命：目录」「天命：草案」
  「天命：正文」「天命：体检」「天命：存档」。
  本插件只有这份说明。core/、codex/、protocols/、aesthetic/、constants/、kb-templates/
  不在本仓库，也不要假装已经加载。
allowed-tools: Read, Glob, Grep, Write
---

# 天命 · 长篇小说协同创作系统

## 本插件实际包含

安装后包内文件是：

- 本 `SKILL.md`
- 插件 `README.md`
- `.codex-plugin/plugin.json`、`pyproject.toml`、`assets/` 图标

下面这些路径**不在本仓库，也不在本插件里**。不要去读，不要声称已绑定，不要编造其中的条款、常数或模板正文：

- `core/`（`boot-sequence.md`、`arbitration.md`、`session-state.md`）
- `codex/`（consistency、narrative-structure、output-discipline、security、system-protocols）
- `protocols/`（outline、toc、draft、main-body、health-check、archive）
- `aesthetic/`
- `constants/global-constants.md`
- `kb-templates/`

仓库 `skills/tianming-novel-system/` 另有一份设计说明、`scripts/conflict-score.py`、`scripts/reference-linter.ps1`，以及 `examples/mini-volume/README.md`。样例五份正文不在仓库里。这些脚本没有打进本插件。引用检查脚本要扫的 `[ID:]` 协议文件同样缺失，不能当成已经通过校验。

## 用户自己的知识库

这五份文件由用户放在自己的项目里，插件不附带：

| 文件 | 作用 |
|---|---|
| `世界基石.md` | 目录、伏笔、状态 |
| `世界观规则.md` | 世界硬规则 |
| `角色档案.md` | 人物 |
| `档案事件.md` | 已发生的事 |
| `文风样本.md` | 文风参照 |

查找顺序：用户这次对话里已经给出的内容，然后是项目根目录里的同名文件。缺哪一份，就在回复里写明文件名，并只给出空标题让用户填。不要编造世界观、人物经历或文风来补洞。

## 指令

没有协议文件时，按下表做，并在回复里说明依据是用户的知识库，不是未随包提供的协议模块。

| 用户指令 | 能做的事 |
|---|---|
| `天命：大纲` | 用已有知识库整理总纲和节奏要点 |
| `天命：规划` | 分卷规划 |
| `天命：目录` | 按用户给出的卷和章范围列目录。参数可写成 `天命：目录 \| 卷1 第1-20章` |
| `天命：草案` | 一章的骨架，标明是草案 |
| `天命：正文` | 按用户知识库和已有目录写正文。不要声称达到某个未随包提供的字数常数 |
| `天命：体检` | 对照用户已有的文件，列出矛盾和缺项 |
| `天命：存档` | 列出建议写回哪些用户文件。用户确认前不要覆盖已有正文 |

「写小说」「写第X章」「检查知识库」等说法走同一套限制。

## 初始化

用户说「初始化」时，只报告真实状态：

```markdown
【天命插件状态】

- 指令入口：已加载（本 SKILL.md）
- 协议模块 core/、codex/、protocols/、aesthetic/、constants/、kb-templates/：仓库未提供
- 《世界基石.md》：已找到 / 缺失
- 《世界观规则.md》：已找到 / 缺失
- 《角色档案.md》：已找到 / 缺失
- 《档案事件.md》：已找到 / 缺失
- 《文风样本.md》：已找到 / 缺失
```

不要写「绝对法典已绑定」或「运行协议已绑定」。

## 约束

1. 找不到的设定不要编。
2. 不要在给用户的正文里留下 `[REF:...]`、`[KERNEL_REF:...]`、`[VAR:...]`。那些标记指向的文件不在本包内。
3. 本插件只存在于本仓库的 self-hosted marketplace `novelclaw-marketplace`。不要说它在官方 Codex 市场另有上架。
