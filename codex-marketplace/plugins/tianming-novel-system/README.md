# 天命 · Tianming Novel System

> 长篇小说协同创作系统

## 简介

「天命」是面向长篇小说项目的多Agent协同创作系统。核心解决：
- ✅ 跨章节世界观一致性
- ✅ 伏笔埋设与回收
- ✅ 节奏控制
- ✅ 文风稳定

## 本包实际包含

随插件安装的是 `skills/tianming-novel-system/SKILL.md`、本 README、`plugin.json`、`pyproject.toml` 和图标。

`core/`、`codex/`、`protocols/`、`aesthetic/`、`constants/`、`kb-templates/` 不在本仓库，因此也不在本插件里。仓库 `skills/tianming-novel-system/scripts/` 里的维护脚本没有打进插件：引用检查所依赖的协议正文不在仓库中。样例目录 `examples/mini-volume/` 只有一份 README，没有五份正文。

## 5 个用户知识库文件

下面五个文件放在用户自己的项目里，本插件不附带：

- `世界基石.md` — 故事核心设定
- `世界观规则.md` — 世界运行规则
- `角色档案.md` — 人物档案
- `档案事件.md` — 重要事件追踪
- `文风样本.md` — 文风参考

## 工作流

```
天命：大纲 → 天命：规划 → 天命：目录 → 天命：草案 → 天命：正文 → 天命：体检 → 天命：存档
```

## 安装

> **前置条件**：`codex --version` ≥ 0.142.5

```bash
# 1. 添加 NovelClaw marketplace
codex plugin marketplace add https://github.com/Louis0719/NovelClaw --sparse codex-marketplace

# 2. 安装天命系统
codex plugin add tianming-novel-system@novelclaw-marketplace
```

## 触发指令

精确指令：`天命：大纲` / `天命：规划` / `天命：目录` / `天命：草案` / `天命：正文` / `天命：体检` / `天命：存档`
自然语言：`写小说` / `写书` / `创作小说` / `开始写作` / `帮我写章节` / `写第X章`

## License

插件 `plugin.json` 的 `license` 字段是 MIT，这次没有改。

技能树 `skills/tianming-novel-system/LICENSE` 是 CC BY-NC-SA 4.0。两份声明不一致，保持原样。