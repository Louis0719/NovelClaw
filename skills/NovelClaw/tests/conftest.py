"""Isolate workbench tests from developer env files and the repo data directory."""
from __future__ import annotations

import base64
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOVELCLAW_ROOT = ROOT / "apps" / "novelclaw"
ISOLATION_DIR = Path(tempfile.mkdtemp(prefix="novelclaw-pytest-"))

SESSION_SECRET = "novelclaw-behavioral-test-secret"
AGENT_API_KEY = "novelclaw-test-agent-key"
FERNET_KEY = base64.urlsafe_b64encode(b"0123456789abcdef0123456789abcdef").decode()

os.environ["APP_DATABASE_URL"] = f"sqlite:///{(ISOLATION_DIR / 'novelclaw.db').as_posix()}"
os.environ["APP_AUTH_DATABASE_URL"] = f"sqlite:///{(ISOLATION_DIR / 'auth.db').as_posix()}"
os.environ["APP_RUNS_DIR"] = str(ISOLATION_DIR / "runs")
os.environ["APP_SESSION_SECRET"] = SESSION_SECRET
os.environ["APP_ENCRYPTION_KEY"] = FERNET_KEY
os.environ["APP_AGENT_API_KEY"] = AGENT_API_KEY
os.environ["WEB_MODELLESS_MODE"] = "1"
os.environ["WEB_UI_LANGUAGE"] = "en"
os.environ["VECTOR_DB_PATH"] = str(ISOLATION_DIR / "vector_db")
os.environ["MEMORY_VECTOR_DB_PATH"] = str(ISOLATION_DIR / "vector_db" / "memory")
os.environ["MEMORY_ONLY_MODE"] = "1"
os.environ["ENABLE_RAG"] = "0"
os.environ["ENABLE_STATIC_KB"] = "0"
os.environ["DISABLE_EMBEDDING_DOWNLOADS"] = "1"
os.environ["LLM_CALL_LOG"] = "0"
os.environ["LLM_API_KEY"] = ""
os.environ["DEEPSEEK_API_KEY"] = ""
os.environ["OPENAI_API_KEY"] = ""
os.environ["CODEX_API_KEY"] = ""

if str(NOVELCLAW_ROOT) not in sys.path:
    sys.path.insert(0, str(NOVELCLAW_ROOT))
