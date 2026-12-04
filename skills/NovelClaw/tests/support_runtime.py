"""Shared constructors for deterministic workbench tests.

LLM methods are replaced before any test calls them. The base URL points at a
closed local port so a missed stub fails immediately instead of calling a provider.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from config import Config
from workflow.executor import CompositiveExecutor

PROSE = (
    "The lockkeeper shut the tide gate before the third bell. "
    "Rain had not come, so the iron stayed sealed, and Mara counted the dry days on the wall."
)

FLAT_JSON = {
    "consistent": True,
    "confidence": 0.91,
    "issues": [],
    "suggestions": [],
    "winner": "tie",
    "overall_score": 0.84,
    "coherence_score": 0.8,
    "novelty_score": 0.2,
    "emotional_score": 0.77,
    "coherence": 0.8,
    "overall": 0.84,
    "analysis": "The tide gate is the promise.",
    "refined_idea": "A lockkeeper keeps a tide gate that opens only in rain.",
    "questions": ["Who else knows the rain rule?"],
    "readiness": 72,
    "ready_hint": "Enough to draft chapter one.",
    "language": "en",
    "style_targets": ["spare"],
    "memory_targets": ["the gate opens only in rain"],
    "genre": "fantasy",
    "style_tags": ["spare"],
    "text_type": "creative",
    "keywords": ["gate", "rain"],
    "target_audience": "adult",
    "language_style": "modern",
    "suggested_length": 5000,
    "complexity": "medium",
}

TURNING_JSON = {
    "foreshadowing": [{"content": "the dry bell", "hint": "rain will open the gate", "position": "opening"}],
    "character_changes": [{"character": "Mara", "change": "starts counting dry days", "reason": "the gate stayed shut"}],
    "plot_twists": [],
    "key_events": [{"event": "the gate is sealed", "significance": "no passage without rain"}],
}


class StubLLM:
    """Stand-in for LLMClient. Records prompts and never opens a socket."""

    def __init__(self):
        self.chat_messages = []
        self.tool_plan = []

    def chat(self, messages, **kwargs):
        self.chat_messages.append(list(messages))
        blob = "\n".join(str(item.get("content") or "") for item in messages)
        if "转折点" in blob or "foreshadowing" in blob:
            return json.dumps(TURNING_JSON, ensure_ascii=False)
        if "JSON" in blob or "json" in blob:
            return json.dumps(FLAT_JSON, ensure_ascii=False)
        return PROSE

    def chat_with_tools(self, messages, tools, **kwargs):
        self.chat_messages.append(list(messages))
        if self.tool_plan:
            return self.tool_plan.pop(0)
        return {"content": "The chapter can stand.", "tool_calls": []}


def tool_call(name: str, args=None, call_id: str = "call-1"):
    return {
        "content": "",
        "tool_calls": [{"id": call_id, "name": name, "args": args or {}}],
    }


def make_config(tmp_path: Path, **overrides) -> Config:
    root = Path(tmp_path)
    os.environ["VECTOR_DB_PATH"] = str(root / "vector_db")
    os.environ["MEMORY_VECTOR_DB_PATH"] = str(root / "vector_db" / "memory")
    os.environ["KNOWLEDGE_VECTOR_DB_PATH"] = str(root / "vector_db" / "knowledge")
    os.environ["STATIC_VECTOR_DB_PATH"] = str(root / "vector_db" / "static_kb")
    os.environ["RUNS_DIR"] = str(root / "runs")
    os.environ["RUN_ID"] = ""
    os.environ["MEMORY_ONLY_MODE"] = "1"
    os.environ["ENABLE_RAG"] = "0"
    os.environ["ENABLE_STATIC_KB"] = "0"
    os.environ["ENABLE_EVALUATOR"] = "0"
    os.environ["DISABLE_EMBEDDING_DOWNLOADS"] = "1"
    os.environ["LLM_CALL_LOG"] = "0"
    os.environ["LANGUAGE"] = "en"
    os.environ["LLM_API_KEY"] = ""
    os.environ["DEEPSEEK_API_KEY"] = ""
    os.environ["OPENAI_API_KEY"] = ""
    os.environ["CODEX_API_KEY"] = ""

    config = Config(require_api_key=False)
    config.api_key = "test-key"
    config.api_base_url = "http://127.0.0.1:9/v1"
    config.llm_call_log = False
    config.language = "en"
    config.memory_only_mode = True
    config.enable_rag = False
    config.enable_static_kb = False
    config.embedding_model = "none"
    config.enable_evaluator = False
    config.runs_dir = str(root / "runs")
    config.run_id = "behavior-run"
    config.vector_db_path = str(root / "vector_db")
    config.memory_vector_db_path = str(root / "vector_db" / "memory")
    for key, value in overrides.items():
        setattr(config, key, value)
    return config


def make_executor(tmp_path: Path, **overrides):
    config = make_config(tmp_path, **overrides)
    executor = CompositiveExecutor(config)
    stub = StubLLM()
    executor.llm_client.chat = stub.chat
    executor.llm_client.chat_with_tools = stub.chat_with_tools
    executor.chapter_counter = 1
    return executor, stub


def message_text(messages) -> str:
    return "\n".join(str(item.get("content") or "") for item in messages)
