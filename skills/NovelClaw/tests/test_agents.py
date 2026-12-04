"""Agent behavior with a stubbed LLM and the real memory system."""
from __future__ import annotations

import json

from agents.character_agent import CharacterAgent
from agents.evaluator_agent import EvaluatorAgent
from agents.idea_copilot_agent import (
    append_assistant_turn,
    append_user_reply,
    build_generation_idea,
    generate_assistant_turn,
    load_state,
    merge_generation_preferences,
    normalize_generation_preferences,
)
from agents.judge_agent import JudgeAgent
from agents.plot_agent import PlotAgent
from agents.retrieval_agent import RetrievalAgent
from agents.world_agent import WorldAgent
from agents.writer_agent import WriterAgent
from rag.memory_system import MemorySystem
from tests.support_runtime import PROSE, StubLLM, make_config, message_text
from utils.language_detector import detect_language


class _RecordingRetriever:
    def __init__(self):
        self.queries = []

    def retrieve(self, query, top_k=None, filter_metadata=None):
        self.queries.append(query)
        return [{"text": "The harbor bell rings three times when the gate seals.", "metadata": {"source": "bell"}}]

    def retrieve_with_context(self, query, context=None, top_k=None):
        self.queries.append(query)
        return "检索到的相关信息：\n[1] The harbor bell rings three times when the gate seals."


def _writer_stack(tmp_path, **config_overrides):
    config = make_config(tmp_path, **config_overrides)
    memory = MemorySystem(config)
    stub = StubLLM()
    writer = WriterAgent(config, stub, memory_system=memory)
    return writer, memory, stub


def test_language_detector_uses_cjk_ratio():
    assert detect_language("") == "en"
    assert detect_language("The harbor stays dry.") == "en"
    assert detect_language("雨" + "abcdefghi") == "en"
    assert detect_language("潮闸未开，锁吏等候。") == "zh"


def test_writer_injects_role_memory_and_length_bounds(tmp_path):
    writer, memory, stub = _writer_stack(tmp_path)
    memory.store_fact_card("The tide gate opens only when it rains.", "harbor")
    memory.store_claw_memory("world_state", "Rain is the only key.", "harbor", metadata={"chapter": 1})
    memory.store_claw_memory("entity_state", "Mara refuses dry-day passage.", "harbor", metadata={"chapter": 1})

    result = writer.generate(
        "Write the gate scene.",
        topic="harbor",
        target_min_chars=40,
        target_max_chars=400,
    )

    sent = message_text(stub.chat_messages[-1])
    assert result["type"] == "writer"
    assert result["content"] == PROSE
    assert "opens only when it rains" in sent
    assert "Rain is the only key." in sent
    assert "Mara refuses dry-day passage." in sent
    assert "40-400" in sent
    assert writer.conversation_history[-1]["content"] == PROSE
    assert "40-400" not in writer.conversation_history[-2]["content"]


def test_role_specific_claw_banks_hide_tool_observations_from_the_character_agent(tmp_path):
    config = make_config(tmp_path)
    memory = MemorySystem(config)
    memory.store_claw_memory(
        "tool_observations",
        "Workspace scan found chapter_01 and no other files.",
        "harbor",
        metadata={"chapter": 1},
    )
    memory.store_claw_memory("entity_state", "Mara refuses dry-day passage.", "harbor", metadata={"chapter": 1})
    stub = StubLLM()
    character = CharacterAgent(config, stub, memory_system=memory)
    retrieval = RetrievalAgent(config, stub, retriever=None, memory_system=memory)

    character_prompt = message_text(character._build_messages("Who is on duty?", topic="harbor"))
    retrieval_prompt = message_text(retrieval._build_messages("What did the scan find?", topic="harbor", use_rag=False))

    assert "Mara refuses dry-day passage." in character_prompt
    assert "Workspace scan found chapter_01" not in character_prompt
    assert "Workspace scan found chapter_01" in retrieval_prompt
    assert character.name == "Character Agent"


def test_plot_and_world_agents_return_their_roles(tmp_path):
    config = make_config(tmp_path, language="zh")
    stub = StubLLM()
    plot = PlotAgent(config, stub, memory_system=MemorySystem(config))
    world = WorldAgent(config, stub, memory_system=MemorySystem(config))

    plot_result = plot.generate("设计潮闸冲突", topic="harbor")
    world_result = world.generate("写下潮闸规则", topic="harbor")

    assert plot_result["type"] == "plot"
    assert plot_result["role"] == "plot"
    assert plot.name == "情节构建Agent"
    assert world_result["type"] == "world"
    assert "中文" in plot.system_prompt or "情节" in plot.system_prompt


def test_retrieval_agent_skips_llm_when_rag_is_off_and_uses_hits_when_present(tmp_path):
    config = make_config(tmp_path)
    stub = StubLLM()
    disabled = RetrievalAgent(config, stub, retriever=None)
    disabled_result = disabled.generate("Find the bell rule.", topic="harbor")
    assert disabled_result["content"] == "RAG is disabled for this run."
    assert disabled_result["retrieved_docs"] == []
    assert stub.chat_messages == []

    retriever = _RecordingRetriever()
    enabled = RetrievalAgent(config, stub, retriever=retriever)
    enabled_result = enabled.generate("Find the bell rule.", topic="harbor")
    assert enabled_result["type"] == "retrieval"
    assert enabled_result["retrieved_docs"][0]["text"].startswith("The harbor bell")
    assert "three times" in message_text(stub.chat_messages[-1])
    assert retriever.queries == ["Find the bell rule."]


def test_writer_uses_retriever_only_when_rag_is_enabled(tmp_path):
    config = make_config(tmp_path)
    memory = MemorySystem(config)
    stub = StubLLM()
    retriever = _RecordingRetriever()
    writer = WriterAgent(config, stub, retriever=retriever, memory_system=memory)
    writer.generate("Write the scene.", topic="harbor", target_min_chars=40, target_max_chars=200)
    assert retriever.queries == []

    config.enable_rag = True
    writer.generate("Write the scene.", topic="harbor", target_min_chars=40, target_max_chars=200)
    assert retriever.queries
    assert "harbor bell rings three times" in message_text(stub.chat_messages[-1])


def test_writer_history_window_keeps_only_the_latest_five_messages(tmp_path):
    writer, _, stub = _writer_stack(tmp_path)
    for index in range(8):
        writer.add_to_history("user", f"old-note-{index}")
    writer.generate("current scene", topic="harbor", target_min_chars=20, target_max_chars=400)
    sent = message_text(stub.chat_messages[-1])
    assert "old-note-0" not in sent
    assert "old-note-2" not in sent
    assert "old-note-7" in sent
    assert "current scene" in sent


def test_evaluator_parses_scores_and_judge_returns_model_text(tmp_path):
    config = make_config(tmp_path)
    stub = StubLLM()
    evaluator = EvaluatorAgent(config, stub)
    judged = evaluator.evaluate_multiple([
        {"type": "writer", "content": PROSE},
    ])
    assert judged["evaluation"]["overall_score"] == 0.84
    assert judged["evaluation"]["coherence_score"] == 0.8
    empty = evaluator.evaluate_multiple([{"type": "plot", "content": "not prose"}])
    assert empty["evaluation"]["overall_score"] == 0.6
    assert empty["raw"] == ""

    judge = JudgeAgent(config, stub)
    result = judge.generate("Pick a winner.")
    parsed = json.loads(result["content"])
    assert result["type"] == "judgment"
    assert parsed["winner"] == "tie"


def test_generation_preferences_and_copilot_turn_roundtrip(monkeypatch):
    normalized = normalize_generation_preferences({
        "generation_scope": "limited",
        "requested_chapters": 0,
        "chapter_pause_mode": "auto",
        "user_request": "keep the rain rule",
    })
    assert normalized["requested_chapters"] == 1
    assert normalized["chapter_pause_mode"] == "run_to_end"

    merged = merge_generation_preferences(
        {"generation_preferences": normalized},
        {"generation_scope": "all", "chapter_pause_mode": "run_to_end"},
    )
    assert merged["generation_scope"] == "all"
    assert merged["requested_chapters"] == 0
    assert merged["chapter_pause_mode"] == "run_to_end"

    forced = normalize_generation_preferences({"generation_scope": "chapter_by_chapter", "chapter_pause_mode": "run_to_end"})
    assert forced["chapter_pause_mode"] == "manual_each_chapter"
    assert normalize_generation_preferences({"generation_scope": "nope"})["generation_scope"] == "auto"

    broken = load_state("{not json")
    assert broken["messages"] == []
    assert broken["preferred_language"] == "en"

    state = append_user_reply(load_state(""), "潮闸只能在雨天打开")
    assert state["preferred_language"] == "zh"
    assert state["messages"][-1]["content"].startswith("潮闸")
    assert append_user_reply(state, "   ")["messages"] == state["messages"]

    class _Client:
        def __init__(self):
            self.messages = []

        def chat(self, messages, **kwargs):
            self.messages = messages
            return json.dumps({
                "analysis": "The rule is the story.",
                "refined_idea": "Mara keeps a gate that opens only in rain.",
                "questions": ["Who else has a key?"],
                "readiness": 140,
                "ready_hint": "Draft chapter one.",
                "language": "zh",
                "style_targets": ["spare"],
                "memory_targets": ["rain opens the gate"],
            })

    client = _Client()
    monkeypatch.setattr("agents.idea_copilot_agent._build_client", lambda *args, **kwargs: client)
    turn = generate_assistant_turn(
        original_idea="a gate by the sea",
        state=state,
        latest_user_reply="潮闸只能在雨天打开",
        provider_spec={"slug": "deepseek", "base_url": "http://127.0.0.1:9/v1", "model": "stub"},
        api_key="test-key",
    )
    assert turn["readiness"] == 100
    assert turn["questions"] == ["Who else has a key?"]
    assert "in Chinese" in client.messages[0]["content"]
    updated = append_assistant_turn(state, turn)
    assert updated["round"] == 1
    assert updated["refined_idea"].startswith("Mara keeps")
    brief = build_generation_idea("a gate by the sea", updated)
    assert brief.startswith("[NovelClaw 生成简报]")
    assert "rain opens the gate" in brief
    assert "generation_scope:" in brief

    monkeypatch.setattr(
        "agents.idea_copilot_agent._build_client",
        lambda *args, **kwargs: type("Bad", (), {"chat": lambda *a, **k: "not json at all"})(),
    )
    fallback = generate_assistant_turn(
        original_idea="a gate by the sea",
        state=load_state(""),
        latest_user_reply="",
        provider_spec={"slug": "deepseek", "base_url": "http://127.0.0.1:9/v1", "model": "stub"},
        api_key="test-key",
    )
    assert fallback["role"] == "assistant"
    assert fallback["refined_idea"] == "a gate by the sea"
    assert fallback["questions"] == []
