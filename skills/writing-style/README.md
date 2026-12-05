# Writing Style Skill

这个目录是写作风格脚本，不是完整的上游模板，也不是日常写作主路径。日常写作是 Codex 插件「墨枢」。本地 FastAPI 工作台只做长篇审阅，和这里不是同一个运行时。

Git 历史和仓库里的 `.skill` 包都没有 `skills/writing-style/SKILL.md`。这里不附带风格规则正文。脚本只会改你已经有的 `SKILL.md`。

## 本目录实际有的文件

```
skills/writing-style/
├── README.md
└── scripts/
    ├── observe.py        # 记录 original / final（零依赖）
    └── improve.py        # 提取 / 应用 / 回滚（需要 LLM CLI）
```

## 脚本做什么

`observe.py` 记录 AI 原稿和你改完的终稿。`improve.py` 用 LLM 看这两版的差别，提取规则，写回你指定的 `SKILL.md`。规则按置信度分 P0/P1/P2，P0 可以自动应用。应用前会备份，可以回滚。

`improve.py` 不会在本目录里新建风格模板。目标文件来自：

- `--target` 指向的文件
- `--skill <目录>` 下面的 `SKILL.md`
- 环境变量 `SKILL_TARGET_PATH`

没有这三项时，它不会改任何 `SKILL.md`。

## 用法

先准备一份你自己的 `SKILL.md`，再在本目录运行：

```bash
python3 scripts/observe.py record-original draft.md
# 你改完之后
python3 scripts/observe.py record-final final.md
python3 scripts/improve.py auto --skill /path/to/your-skill-dir
```

`observe.py` 是纯 Python。`improve.py` 会按这个顺序找 LLM 命令：

- `claude`（Claude Code）
- `llm`（`pip install llm`）
- 环境变量 `IMPROVE_LLM_CMD`

完整模板在上游仓库 [jzOcb/writing-style-skill](https://github.com/jzOcb/writing-style-skill)。本仓库没有把它的 `SKILL.md` 复制进来。
