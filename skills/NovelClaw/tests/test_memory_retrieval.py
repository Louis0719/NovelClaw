"""Behavioral tests for the memory-only retrieval path.

NovelClaw defaults to MEMORY_ONLY_MODE, which keeps a JSON index and ranks it
lexically. These tests fail if storage, topic scope, or recall breaks.
"""
from __future__ import annotations

import json

from rag.document_processor import DocumentProcessor
from rag.memory_system import MemorySystem
from rag.retriever import Retriever
from tests.support_runtime import make_config


def _memory(tmp_path) -> MemorySystem:
    return MemorySystem(make_config(tmp_path))


def test_lexical_recall_ranks_exact_fact_and_ignores_other_topics(tmp_path):
    memory = _memory(tmp_path)
    memory.store_fact_card("The tide gate opens only when it rains.", "harbor", card_type="rule")
    memory.store_fact_card("The desert well is salted.", "desert", card_type="rule")
    memory.store_character(
        "Mara",
        "Mara keeps the harbor gate and will not open it on a dry day.",
        "harbor",
        attributes={"role": "lockkeeper"},
    )

    harbor_hits = memory.retrieve_memories("tide gate rain", topic="harbor", top_k=5)
    texts = [item["text"] for item in harbor_hits]
    assert any("opens only when it rains" in text for text in texts)
    assert all("salted" not in text for text in texts)
    assert harbor_hits[0]["text"].startswith("The tide gate") or "rains" in harbor_hits[0]["text"]
    assert harbor_hits[0]["metadata"]["topic"] == "harbor"

    desert_hits = memory.retrieve_memories("tide gate", topic="desert", top_k=5)
    assert all("tide gate" not in item["text"] for item in desert_hits)

    characters = memory.get_characters_by_topic("harbor")
    assert [item["name"] for item in characters] == ["Mara"]
    assert memory.get_characters_by_topic("desert") == []


def test_global_topic_is_visible_to_every_story_and_unknown_bank_is_working_set(tmp_path):
    memory = _memory(tmp_path)
    memory.store_claw_memory("continuity_facts", "Names do not change between chapters.", "global")
    memory.store_claw_memory("not-a-real-bank", "Hold this in the working set.", "harbor")

    visible = memory.get_claw_memories("harbor", banks=["continuity_facts", "working_set"])
    assert visible["continuity_facts"][0]["content"] == "Names do not change between chapters."
    assert visible["working_set"][0]["bank"] == "working_set"
    assert visible["working_set"][0]["content"] == "Hold this in the working set."
    assert "not-a-real-bank" not in memory.memory_index["claw"]


def test_relevant_context_includes_recent_facts_and_claw_memory(tmp_path):
    memory = _memory(tmp_path)
    memory.store_outline(
        "Mara is still counting dry days.",
        "harbor",
        structure={"kind": "rolling_summary"},
    )
    memory.store_fact_card("The third bell means the gate is sealed.", "harbor", card_type="timeline")
    memory.store_claw_memory(
        "world_state",
        "Rain is the only key to the tide gate.",
        "harbor",
        metadata={"chapter": 2},
    )

    context = memory.get_relevant_context("What opens the gate?", topic="harbor", language="en")
    assert "=== Rolling Summary (Global Progress) ===" in context
    assert "counting dry days" in context
    assert "=== Recent Key Fact Cards ===" in context
    assert "third bell" in context
    assert "=== WORLD_STATE" in context
    assert "[chapter=2]" in context
    assert "only key" in context

    chinese = memory.get_relevant_context("闸门怎么开？", topic="harbor", language="zh")
    assert "=== 滚动摘要（全局进度）===" in chinese
    assert "=== 关键事实卡片（最近）===" in chinese


def test_chapter_state_truncates_long_prose_and_keeps_revision_notes(tmp_path):
    memory = _memory(tmp_path)
    long_story = "雨" * 2000
    memory.store_chapter_claw_state(
        "harbor",
        3,
        title="Dry Bell",
        outline_text="The gate stays shut.",
        summary_text="Mara waits.",
        fact_cards=["The gate has one key, and it is rain.", ""],
        story_text=long_story,
        consistency_issues=["Mara opened the gate on a dry day."],
        reward_score=0.42,
        issues_count=1,
    )

    briefs = memory.get_claw_memories("harbor", banks=["chapter_briefs"])["chapter_briefs"]
    facts = memory.get_claw_memories("harbor", banks=["continuity_facts"])["continuity_facts"]
    notes = memory.get_claw_memories("harbor", banks=["revision_notes"])["revision_notes"]
    working = memory.get_claw_memories("harbor", banks=["working_set"], limit_per_bank=10)["working_set"]
    assert briefs[-1]["metadata"]["chapter"] == 3
    assert "Dry Bell" in briefs[-1]["content"]
    assert len(facts) == 1
    assert facts[0]["content"].startswith("The gate has one key")
    snapshot = next(item for item in working if item["metadata"].get("kind") == "story_snapshot")
    assert snapshot["content"].endswith("...")
    assert len(snapshot["content"]) < len(long_story)
    assert "reward=0.420" in snapshot["content"]
    assert "Mara opened the gate" in notes[-1]["content"]


def test_memory_index_persists_and_upgrades_a_legacy_file(tmp_path):
    config = make_config(tmp_path)
    index_path = tmp_path / "vector_db" / "memory" / "memory_index.json"
    index_path.parent.mkdir(parents=True)
    index_path.write_text(
        json.dumps({"texts": [{"topic": "harbor", "content": "legacy bell"}]}),
        encoding="utf-8",
    )

    upgraded = MemorySystem(config)
    assert upgraded.memory_index["schema_version"] == 2
    assert set(MemorySystem.CLAW_BANKS).issubset(upgraded.memory_index["claw"])
    assert upgraded.memory_index["texts"][0]["content"] == "legacy bell"

    upgraded.store_plot_point("The bell rings only after the gate seals.", "harbor", position="opening")
    reloaded = MemorySystem(config)
    hits = reloaded.retrieve_memories("legacy bell", topic="harbor", memory_types=["generated_text"])
    assert hits and "legacy bell" in hits[0]["text"]
    outline = reloaded.get_outline_by_topic("harbor")
    assert outline is None
    plots = reloaded.retrieve_memories("bell rings", topic="harbor", memory_types=["plot_point"])
    assert plots[0]["metadata"]["position"] == "opening"


def test_disabled_retriever_returns_caller_context_without_a_vector_store(tmp_path):
    config = make_config(tmp_path)
    retriever = Retriever(config)
    assert retriever.enabled is False
    assert retriever.vector_store is None
    retriever.add_knowledge("This must not be indexed.")
    assert retriever.retrieve("indexed") == []
    assert retriever.retrieve_with_context("query", context="caller context") == "caller context"


def test_document_processor_chunks_and_stays_offline(tmp_path):
    config = make_config(tmp_path, chunk_size=80, chunk_overlap=10)
    processor = DocumentProcessor(config)
    source = "Harbor bell. " * 40
    chunks = processor.split_documents(source)
    assert len(chunks) >= 2
    assert chunks[0].startswith("Harbor bell.")
    assert source.strip().endswith(chunks[-1].strip()[-8:])
    embeddings = processor.get_embeddings(chunks)
    assert embeddings.shape == (len(chunks), 4)
    assert float(embeddings.sum()) == 0.0
    processed = processor.process_document(source, doc_id="harbor")
    assert processed[0]["id"] == "harbor_chunk_0"
    assert processed[0]["metadata"]["total_chunks"] == len(processed)
