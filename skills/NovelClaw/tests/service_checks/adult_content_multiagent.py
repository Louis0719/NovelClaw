"""Confirm the multiagent agent copies use the same adult-writing gate."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import types
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[2] / "apps" / "multiagent"
sys.path.insert(0, str(APP_ROOT))

ISOLATION = Path(tempfile.mkdtemp(prefix="multiagent-adult-"))
os.environ["APP_DATABASE_URL"] = f"sqlite:///{(ISOLATION / 'multiagent.db').as_posix()}"
os.environ["APP_RUNS_DIR"] = str(ISOLATION / "runs")
os.environ["VECTOR_DB_PATH"] = str(ISOLATION / "vector_db")
os.environ["MEMORY_VECTOR_DB_PATH"] = str(ISOLATION / "vector_db" / "memory")
os.environ["MEMORY_ONLY_MODE"] = "1"
os.environ["ENABLE_RAG"] = "0"
os.environ["ENABLE_STATIC_KB"] = "0"
os.environ["DISABLE_EMBEDDING_DOWNLOADS"] = "1"
os.environ["LLM_API_KEY"] = ""

_chroma = types.ModuleType("chromadb")
_chroma_config = types.ModuleType("chromadb.config")
_chroma_config.Settings = object
_chroma.config = _chroma_config
sys.modules.setdefault("chromadb", _chroma)
sys.modules.setdefault("chromadb.config", _chroma_config)

from agents.evaluator_agent import EvaluatorAgent  # noqa: E402
from agents.judge_agent import JudgeAgent  # noqa: E402
from config import Config  # noqa: E402
from content_policy import (  # noqa: E402
    checkpoint_after_deai_check,
    checkpoint_before_chapter_outline,
    normalize_project_state,
)


class _Stub:
    def __init__(self):
        self.messages = []

    def chat(self, messages, **kwargs):
        self.messages.append(list(messages))
        return json.dumps({"overall_score": 0.5, "coherence_score": 0.5, "winner": "tie"})


def main() -> None:
    missing = normalize_project_state({"genre": "系统"})
    assert missing["content_rating"] == "general"
    assert missing["adult_mode"]["enabled"] is False

    adult = {
        "content_rating": "adult",
        "adult_mode": {
            "enabled": True,
            "confirmed_at": "2026-01-01T00:00:00+00:00",
            "min_character_age": 18,
            "user_ack_no_minors_sexual": True,
        },
        "characters": [{"name": "Lin", "age": 28}],
        "sexual_content": False,
    }
    config = Config(require_api_key=False)
    config.language = "en"
    config.api_key = "test-key"
    config.embedding_model = "none"
    config.enable_rag = False
    stub = _Stub()
    evaluator = EvaluatorAgent(config, stub)
    evaluator.evaluate_multiple([{"type": "writer", "content": "The gate stayed shut."}])
    general_prompt = next(item["content"] for item in stub.messages[-1] if item["role"] == "user")
    assert "[Review context]" not in general_prompt

    evaluator.evaluate_multiple(
        [{"type": "writer", "content": "The gate stayed shut."}],
        project_state=adult,
    )
    adult_prompt = [item["content"] for item in stub.messages[-1] if item["role"] == "user"][-1]
    assert adult_prompt.startswith("[Review context]")

    before = len(stub.messages)
    refused = evaluator.evaluate_multiple(
        [{"type": "writer", "content": "The gate stayed shut."}],
        project_state=adult,
        characters=[{"name": "A", "age": 16}],
        sexual_content=True,
    )
    assert len(stub.messages) == before
    assert refused["rejected"] is True

    judge = JudgeAgent(config, stub)
    judge.generate("Pick a winner.")
    judge_prompt = next(item["content"] for item in stub.messages[-1] if item["role"] == "user")
    assert judge_prompt == "Pick a winner."

    outline = checkpoint_before_chapter_outline(
        adult,
        characters=[{"name": "A", "age": 16}],
        sexual_content=True,
    )
    assert outline.allowed is False
    report = {"items": ["item"], "dimensions": {"pacing": 1}}
    deai = checkpoint_after_deai_check(
        adult,
        report,
        characters=[{"name": "A", "age": "不明"}],
        sexual_content=True,
    )
    assert deai.allowed is False
    assert deai.deai_report is report
    assert report == {"items": ["item"], "dimensions": {"pacing": 1}}


if __name__ == "__main__":
    main()
