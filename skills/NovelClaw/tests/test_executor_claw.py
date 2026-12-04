"""Executor planning helpers, reward scoring, and one real OpenClaw chapter loop."""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path

from rag.realtime_editor import RealtimeEditor
from tests.support_runtime import PROSE, make_executor, tool_call
from workflow.claw_manager import OpenClawManager, _ask_user_web
from workflow.reward_system import RewardSystem


def _structured_text(length: int = 1000) -> str:
    prefix = "第一章\n\n"
    return prefix + ("a" * (length - len(prefix)))


def test_reward_scores_structure_length_and_consistency_issues(tmp_path):
    executor, _ = make_executor(tmp_path)
    reward = RewardSystem(executor.config)
    perfect_text = _structured_text(1000)
    perfect = reward.calculate_reward(
        perfect_text,
        {"coherence_score": 1, "overall_score": 1, "emotional_score": 0},
        consistency_result={"overall_confidence": 1, "all_issues": []},
        target_length=1000,
    )
    flawed = reward.calculate_reward(
        perfect_text,
        {"coherence_score": 1, "overall_score": 1, "emotional_score": 0},
        consistency_result={"overall_confidence": 1, "all_issues": ["x"] * 10},
        target_length=1000,
    )
    assert round(perfect["structure_score"], 6) == 1.0
    assert perfect["length_score"] == 1.0
    assert round(perfect["total_reward"], 6) == 1.0
    assert round(flawed["consistency_score"], 6) == 0.7
    assert flawed["total_reward"] < perfect["total_reward"]

    assert reward.should_continue(
        {"total_reward": 0.9},
        iteration=1,
        target_length=1000,
        current_length=1000,
    ) is False
    assert reward.should_continue(
        {"total_reward": 0.2},
        iteration=1,
        target_length=1000,
        current_length=100,
    ) is True
    assert reward.should_continue(
        {"total_reward": 0.2},
        iteration=executor.config.max_iterations,
        target_length=1000,
        current_length=100,
    ) is False


def test_executor_parses_outlines_names_and_length_bounds(tmp_path):
    executor, _ = make_executor(tmp_path)
    assert executor._cn2num("十二") == 12
    assert executor._cn2num("二十") == 20
    assert executor._cn2num("10") == 10
    assert executor._estimate_chapter_count(20000) == 7
    assert executor._estimate_chapter_count(1000) == 5
    assert executor._estimate_chapter_count(500000) == 30
    assert executor._normalize_target_length("about 8000 words") == 8000
    assert executor._normalize_target_length("no digits here") == 5000

    outline = "\n".join([
        "第一章 干铃",
        "潮闸关闭。",
        "第二章 雨来",
        "闸门打开。",
    ])
    chapters = executor._split_outline_to_chapters(outline)
    assert [item["chapter"] for item in chapters] == [1, 2]
    assert chapters[0]["title"] == "干铃"
    assert "潮闸关闭" in chapters[0]["content"]
    assert executor._extract_book_title("书名是《潮闸》") == "潮闸"
    assert executor._extract_main_characters("顾承泽（男主），苏晚晴（女主）") == ["顾承泽", "苏晚晴"]
    assert executor._is_valid_character_name("母亲") is False

    executor.memory_system.store_outline(
        "本章写到 3200-3600字 后收束。",
        "harbor",
        structure={"kind": "chapter_outline", "chapter": 1, "title": "干铃"},
    )
    low, high, source = executor._get_chapter_length_bounds("harbor", 1, 1000)
    assert (low, high, source) == (3200, 3600, "chapter_outline")

    dirty = "第一章 干铃\n\nMara waited.\n\n（未完待续）\n"
    assert "未完待续" not in executor._sanitize_chapter_text(dirty, 1)
    assert executor._sanitize_chapter_continuation("Chapter 1: Dry Bell\n\nShe waited.", 1) == "She waited."

    executor._write_chapter_file(1, PROSE, iteration=2, topic="harbor")
    written = Path(executor.config.runs_dir) / executor.config.run_id / "chapters" / "chapter_01_iter_02_final.txt"
    text = written.read_text(encoding="utf-8")
    assert text.startswith("Book: harbor")
    assert "tide gate" in text


def test_retry_and_judge_use_score_issues_and_model_choice(tmp_path):
    executor, stub = make_executor(tmp_path)
    short = {
        "story_length": 10,
        "reward_score": 0.95,
        "issues_count": 0,
        "evaluation": {},
    }
    dirty = {
        "story_length": 100,
        "reward_score": 0.95,
        "issues_count": 2,
        "evaluation": {},
    }
    weak = {
        "story_length": 100,
        "reward_score": 0.4,
        "issues_count": 0,
        "evaluation": {},
    }
    suggested = {
        "story_length": 100,
        "reward_score": 0.8,
        "issues_count": 0,
        "evaluation": {"suggestions": ["tighten the ending"]},
    }
    accepted = {
        "story_length": 100,
        "reward_score": 0.9,
        "issues_count": 0,
        "evaluation": {"suggestions": ["tighten the ending"]},
    }
    assert executor._should_retry_chapter(short, 40, 400) is True
    assert executor._should_retry_chapter(dirty, 40, 400) is True
    assert executor._should_retry_chapter(weak, 40, 400) is True
    assert executor._should_retry_chapter(suggested, 40, 400) is True
    assert executor._should_retry_chapter(accepted, 40, 400) is False

    winner = executor._judge_between_candidates(
        {"story_text": "version A " + PROSE},
        {"story_text": "version B " + PROSE},
    )
    assert winner == "tie"
    assert stub.chat_messages
    assert "version B" in json.dumps(stub.chat_messages[-1])


def test_turning_points_and_realtime_editor_use_memory_without_a_provider(tmp_path):
    executor, _ = make_executor(tmp_path)
    points = executor.turning_point_tracker.detect_turning_points(PROSE, "harbor")
    assert points[0]["type"] == "foreshadowing"
    assert points[0]["content"]["content"] == "the dry bell"
    assert any(item["type"] == "character_changes" for item in points)
    executor.turning_point_tracker.record_turning_point("foreshadowing", points[0]["content"], "harbor")
    notes = [
        item for item in executor.memory_system.memory_index["outlines"]
        if item.get("structure", {}).get("kind") == "turning_point"
    ]
    assert notes[-1]["topic"] == "harbor"

    editor = RealtimeEditor(
        executor.config,
        executor.llm_client,
        executor.memory_system,
        executor.turning_point_tracker,
    )
    modifications = editor.detect_modification_needs(
        PROSE,
        "harbor",
        consistency_result={"all_issues": ["人物性格前后矛盾", "情节跳跃"]},
    )
    assert modifications[0]["suggestion"] == "请检查人物行为是否符合其性格设定，确保前后一致。"
    assert "情节" in modifications[1]["suggestion"]
    assert editor.apply_modifications(PROSE, [], "harbor") == PROSE


def test_openclaw_loop_inspects_workspace_asks_user_and_drafts(tmp_path):
    executor, stub = make_executor(tmp_path, claw_max_steps=6)
    executor.config.enabled_capabilities = {
        "inspect_workspace",
        "retrieve_context",
        "draft_chapter",
        "rewrite_chapter",
        "finalize",
        "dynamic_memory",
    }
    answers = []
    stub.tool_plan = [
        tool_call("inspect_workspace", call_id="inspect"),
        tool_call("ask_user", {"question": "Keep the rain rule?"}, call_id="ask"),
        tool_call("finalize", {"reason": "the gate rule is in the draft"}, call_id="done"),
    ]
    manager = OpenClawManager(executor, user_interaction_hook=lambda question: answers.append(question) or "Keep it.")
    tool_names = {item["function"]["name"] for item in manager._build_enabled_tools()}
    assert "inspect_workspace" in tool_names
    assert "plot_strategy" not in tool_names
    assert "sync_storyboard" not in tool_names
    assert "finalize" in tool_names

    final = manager.run_chapter_loop(
        topic="harbor-gate",
        round_results=[],
        generated_content=[],
        genre="fantasy",
        style_tags=["spare"],
        chapter_target=160,
        chapter_min_required=40,
        chapter_max_allowed=800,
    )

    assert answers == ["Keep the rain rule?"]
    assert "tide gate" in final["story_text"]
    assert final["reward_score"] > 0
    assert final["story_length"] == len(final["story_text"])
    progress = (Path(executor.config.runs_dir) / executor.config.run_id / "progress.log").read_text(encoding="utf-8")
    assert "claw_ask_user" in progress
    assert "Keep it." in progress
    assert "claw_loop_complete" in progress
    observations = executor.memory_system.get_claw_memories("harbor-gate", banks=["tool_observations"])
    assert observations["tool_observations"]
    assert "harbor-gate" in observations["tool_observations"][-1]["content"]
    workspace = Path(executor.config.runs_dir) / executor.config.run_id / "workspace"
    assert any(workspace.rglob("*.md"))
    briefs = executor.memory_system.get_claw_memories("harbor-gate", banks=["task_briefs"])["task_briefs"]
    assert "genre=fantasy" in briefs[-1]["content"]


def test_pending_interrupt_defers_the_tool_that_was_just_chosen(tmp_path, monkeypatch):
    executor, stub = make_executor(tmp_path, claw_max_steps=4)
    run_dir = tmp_path / "interrupt-run"
    run_dir.mkdir()
    monkeypatch.setenv("RUN_ID", "interrupt-run")
    monkeypatch.setenv("APP_RUNS_DIR", str(tmp_path))

    def interrupt_then_plot(messages, tools, **kwargs):
        (run_dir / "claw_interrupt.json").write_text(
            json.dumps({"messages": [{"message": "Stop. Keep the gate shut."}]}),
            encoding="utf-8",
        )
        return tool_call("plot_strategy", call_id="plot")

    calls = {"plot": 0}
    original = executor.agents["plot"].generate

    def counting_generate(*args, **kwargs):
        calls["plot"] += 1
        return original(*args, **kwargs)

    executor.agents["plot"].generate = counting_generate
    executor.config.enabled_capabilities = {
        "plot_strategy",
        "draft_chapter",
        "finalize",
        "dynamic_memory",
    }
    manager = OpenClawManager(executor, user_interaction_hook=lambda _question: "unused")
    sequence = {"n": 0}

    def two_step(messages, tools, **kwargs):
        sequence["n"] += 1
        if sequence["n"] == 1:
            return interrupt_then_plot(messages, tools)
        return tool_call("finalize", {"reason": "stopped"}, call_id="done")

    executor.llm_client.chat_with_tools = two_step
    final = manager.run_chapter_loop(
        topic="harbor-gate",
        round_results=[],
        generated_content=[],
        genre=None,
        style_tags=None,
        chapter_target=160,
        chapter_min_required=40,
        chapter_max_allowed=800,
    )
    assert calls["plot"] == 0
    assert "tide gate" in final["story_text"]
    progress = (Path(executor.config.runs_dir) / executor.config.run_id / "progress.log").read_text(encoding="utf-8")
    assert "claw_interrupt_defer" in progress


def test_web_ask_user_reads_a_reply_file_and_cli_mode_does_not_block(tmp_path, monkeypatch):
    assert _ask_user_web("Are you there?") == "(no reply — not in web mode)"

    run_dir = tmp_path / "web-run"
    run_dir.mkdir()
    monkeypatch.setenv("RUN_ID", "web-run")
    monkeypatch.setenv("APP_RUNS_DIR", str(tmp_path))

    def reply_when_asked():
        ask_path = run_dir / "claw_ask.json"
        for _ in range(100):
            if ask_path.exists():
                (run_dir / "claw_reply.json").write_text(
                    json.dumps({"answer": "Keep the rain rule."}),
                    encoding="utf-8",
                )
                return
            time.sleep(0.02)

    threading.Thread(target=reply_when_asked, daemon=True).start()
    assert _ask_user_web("Keep the rain rule?", timeout=5) == "Keep the rain rule."
    assert not (run_dir / "claw_ask.json").exists()
    assert not (run_dir / "claw_reply.json").exists()
