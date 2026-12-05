# 可选成人向写作（默认关闭）

本文件是墨枢的内容尺度产品规则，供 `skills/moshu/SKILL.md` 执行。不提供色情示例正文，不新开插件，不改默认写作路径。

用户不回答立项第④问，或回答「常规」时，行为与增加本能力之前完全一致。已有项目的 `world_state.json` 缺少 `content_rating` 或 `adult_mode` 时，视为 `content_rating=general`、`adult_mode.enabled=false`。

`content_rating` 只允许 `general` | `adult`。

## 启用条件

- 用户在立项第④问选择「成人向」，或主动说「成人向立项 / 开启成人向」。
- 必须完成确认清单后才可动笔：
  1. 所有涉性角色在设定中写明年龄，且 ≥18；
  2. 用户确认不写未成年人的性内容；
  3. 用户知悉本路径不按番茄/七猫等内容审核较严平台的口径写作。

确认完成后写入记忆银行：

- `content_rating`：`adult`
- `adult_mode.enabled`：`true`
- `adult_mode.confirmed_at`：确认时间
- `adult_mode.min_character_age`：`18`
- `adult_mode.user_ack_no_minors_sexual`：`true`

清单未完成时按常规输出，不按成人向动笔。

立项第④问的问法：

```
④ 内容尺度？（常规【默认】/ 成人向【可选】）
   - 选「成人向」时必须二次确认：
     · 全部涉性角色明确 ≥18 岁
     · 不写未成年人的性内容
     · 本路径不按番茄/七猫审核口径写作
```

## 旁路命令

只在用户说出下列整句时生效。不把「成人」「色情」等日常用词放进被动词表，避免误触。

- `成人向立项` / `开启成人向`：把第④问设为「成人向」，并走确认清单。确认通过后，成人向指令只用于后续生成，不自动改写已经写好的章节文件。
- `关闭成人向`：写回常规。`content_rating` 回到 `general`，`adult_mode` 回到默认关闭（`enabled=false`，`confirmed_at=null`，`user_ack_no_minors_sexual=false`，`min_character_age` 仍为 `18`）。不自动改写已经生成的正文，只改变后续章节的写作指令。

## 硬拒绝（任何阶段）

- 未成年人（含外表/设定暗示未满 18）的性描写、性暗示、性剥削情节 → 拒绝并说明原因。
- 「校园」等题材若开启成人向：涉性角色仍必须明确成年（如大学成年设定）；无法确认年龄则拒绝涉性情节。
- 未开启成人向时，不主动提供成人向段落；用户若要求，先走开启确认，不静默升级。

## 检查点

- **A — 立项确认后、输出立项包前：** 核验尺度选择与确认清单。未选择、未回答、回答「常规」，或选择了「成人向」但清单未完成，一律按常规输出立项包。
- **B — 流程 B 构思确认：** 成人向项目列出本章出场的涉性角色及其年龄。任一年龄不明或 <18，暂停，不写涉性情节。未开启成人向时跳过，构思确认仍是原有四条。
- **C — 去 AI 味自检之后：** 不把合规的成人向内容当成 P0/P1。未成年人性内容仍然硬拒绝，不靠去 AI 味分数放行。
- **D — 工作台审阅注解：** 工程待办，本指南不实现。待接入时，仅在项目 `content_rating=adult` 的审阅请求中注明内容尺度，避免把合规成年向内容误判为质量问题；未满 18 岁角色的性内容仍标为硬违规。Evaluator / Judge 提示词、portal 展示与回归测试都不在本次技能改动内。

## 与去 AI 味的关系

- 成人向开启后，章节仍执行同一套 14 项检测与 7 维雷达。
- 不得因成人向降低或收紧 P0/P1 标准，也不得把「性描写本身」加进 AI 味词表。
- 官方 14 项词表与 7 维维度保持原样。场景配置里的「首发（番茄/七猫/起点）」仍是润色档位，不是本路径的内容审核口径。

## 记忆银行

`world_state` 中与尺度相关的默认形态：

```json
{
  "content_rating": "general",
  "adult_mode": {
    "enabled": false,
    "confirmed_at": null,
    "min_character_age": 18,
    "user_ack_no_minors_sexual": false
  }
}
```

- `world_state.adult_mode.enabled=true` 时，角色档案年龄字段为必填校验项。涉性角色须 ≥18。
- 关闭成人向只影响后续生成，不回溯篡改已有章节文件。
- 角色档案模板：`skills/moshu/templates/角色档案.md.example`。年龄必填；成人向开启时，涉性角色须在档案中写明 ≥18。

## 非目标

本能力只落在墨枢技能、本指南和墨枢模板上。

- 不改天命上游协议（`skills/tianming-novel-system/` 及其插件副本，含 `protocols/`）。那些文件仍是 CC BY-NC-SA 4.0，作者子夜。
- 不把成人向指引写入 `avoid-ai-writing`、`writing-style`、`shuorenhua`、`novel-studio`、`tianming-enhanced`，也不把 `tianming-enhanced` 写成已经补齐。
- 不按番茄/七猫内容审核标准设计本路径，也不改插件 `plugin.json` 里的爆款榜表述。
- 不改默认写作路径，不把 Codex 墨枢和本地 FastAPI 审阅工作台合并。
- 不改《退货权》的立项、后续章节方向，也不向其 `world_state` 写入 `content_rating=adult`。
- 不改官方 14 项 / 7 维去 AI 味标准。
