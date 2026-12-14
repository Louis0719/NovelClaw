# Changelog

Dates and summaries below come from the GitHub Releases and from commits on `main`. Plugin versions are the packages under `codex-marketplace/plugins/`. They do not use the same number as the repository release: release **v0.3.1** ships marketplace **moshu 2.2.1**, **novel-reader 1.0.0**, and **tianming-novel-system 1.0.0**.

This repository’s marketplace is the self-hosted `novelclaw-marketplace` in `codex-marketplace/`. These notes do not describe an official Codex marketplace listing.

## Unreleased

- Moshu skill **2.2.2**: scene cards, dialogue, objects, and chapter-end hooks are part of writing and review. Review order is enjoyment, then continuity and the chapter outline, then the unchanged 14-item / 7-dimension de-AI check, then content rating. Adult writing stays off by default. No new GitHub Release. The FastAPI workbench is unchanged.
- Same skill, still 2.2.2: conflicting accounts, dropped objects, a reaction to odd speech, paired thoughts, document verbs, scene backfill, a small unexplained reaction as foreshadowing, desire shown by action, and a new agreement after a secret. Adult scenes, still off by default, can hand over an object or redefine the relationship afterward.

- Restore the 天命 protocol from [zy-zmc/tianming-skill](https://github.com/zy-zmc/tianming-skill) `main` at `6a0fdd071f768b5e0dbf6a8ac3f7c1e8b3ff120f` into `skills/tianming-novel-system/` and `codex-marketplace/plugins/tianming-novel-system/skills/tianming-novel-system/`. Both copies match that commit. The plugin package version stays 1.0.0. No new GitHub Release.
- The repository `LICENSE` stays MIT. The 天命 skill tree stays CC BY-NC-SA 4.0 (author 子夜), including its original `LICENSE`. The tianming plugin manifest `license` is `CC-BY-NC-SA-4.0`.
- Docs: Codex 墨枢 is the daily writing path. The FastAPI workbench is long-form review only, and it is not that runtime. Drop 「9 维度淘汰制」 where no such checklist exists. 墨枢 scoring in the docs follows the shipped 14 项 / 7 维 list. Workbench review follows Evaluator / Judge. `avoid-ai-writing`, `writing-style`, `shuorenhua`, `novel-studio`, and `tianming-enhanced` stay incomplete and are not the main path. `review.md`, `adapt.md`, `platform-standards.md`, and `compliance.md` are still absent upstream and were not added.

- novel-reader fetches public 番茄小说 and 七猫 book records and chapter catalogs, normalizes them, and can store that JSON. Locked chapters are not requested. This does not add a hit-rate dashboard.

Documentation and packaging on `main` after tag `v0.3.1` (no newer GitHub Release):

- Reorder the English workbench roadmap so shipped v0.2.1 sits above v0.2.0, matching the Chinese README and the GitHub release times.
- State the registered capability count as 19, and the manager-action count as 11.
- List all seven tianming commands (大纲、规划、目录、草案、正文、体检、存档) in the plugin blurb. `python3 novel_reader.py sites` now calls `cmd_sites`. JPEG files that were named `.png` are now `.jpg`.
- Note the existing tianming license split: `skills/tianming-novel-system/LICENSE` is CC BY-NC-SA 4.0, and the plugin manifest still says MIT.
- Stop READMEs from treating missing tianming manuscripts, protocol trees, writing-style `SKILL.md`, and shuorenhua asset/eval/install trees as files in this repo.

- Align user-facing docs with release v0.3.1 and marketplace moshu 2.2.1. `skills/moshu/SKILL.md` and the two templates that skill cites now match the marketplace copies.
- Add this changelog and a root `PRIVACY.md`. The moshu plugin `privacyPolicyURL` points at `PRIVACY.md` on `main`.
- Copy the existing `skills/novel-reader/novel_reader.py` into the novel-reader plugin. No new site adapters.
- Stop the tianming plugin skill from telling the agent to load `core/`, `codex/`, `protocols/`, `aesthetic/`, `constants/`, and `kb-templates/`. Those directories are not in this repository. The plugin version stays 1.0.0.

Already on `main` after the v0.3.1 tag, before this packaging pass:

- 2026-12-03 — Remove unrelated skills and add NovelClaw pytest CI (`skills/NovelClaw` only) (#6).
- 2026-08-19 — Remove four root JS debug scripts; add the MIT `LICENSE`; bump the README version badge from v0.2.1 to v0.3.1.
- 2026-08-17 — Expand the Chinese and English workbench READMEs (#4, #5).

## [v0.3.1] — 2026-08-16

[Release](https://github.com/Louis0719/NovelClaw/releases/tag/v0.3.1). Tag `v0.3.1` is commit `f90c958`. Marketplace moshu moves to **2.2.1**.

- Haiku scoring mode, a model-choice table, and token fields on `world_state.json`.
- Aggressive rewrites stay on Sonnet.
- Release name: 墨枢 v0.3.1 · moshu v2.2.1 成本控制（降本 90%）.

## [v0.3.0] — 2026-08-16

[Release](https://github.com/Louis0719/NovelClaw/releases/tag/v0.3.0). Marketplace moshu **2.2.0**.

- AI-taste score, 7-dimension radar, author style fingerprint, LLM-watermark checks, and human-reference rewrite.
- Plugin templates and version fields fixed in that release.

## [v0.2.1] — 2026-08-16

[Release](https://github.com/Louis0719/NovelClaw/releases/tag/v0.2.1).

- Codex install docs: CLI ≥ 0.142.5, `--sparse codex-marketplace`, Playwright, and upgrade commands.
- Marketplace `authentication` must be `ON_INSTALL` or `ON_USE`, not `NONE`.

## [v0.2.0] — 2026-08-16

[Release](https://github.com/Louis0719/NovelClaw/releases/tag/v0.2.0).

- First `codex-marketplace/` with moshu 2.1.0, novel-reader 1.0.0, and tianming-novel-system 1.0.0.
- Workbench bugfixes called out in that release (`evaluator`/`judge` `KeyError`, partial JSON parsing, `max_tokens`).

## [v0.1.0] — 2026-07-30

[Release](https://github.com/Louis0719/NovelClaw/releases/tag/v0.1.0).

- First public workbench release: multi-agent writing, de-AI checks, and local startup docs.
