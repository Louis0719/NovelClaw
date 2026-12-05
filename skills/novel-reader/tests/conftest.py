"""Let novel-reader tests import the skill directory without a browser install."""

import sys
import types
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
if str(SKILL_DIR) not in sys.path:
    sys.path.insert(0, str(SKILL_DIR))

try:
    import playwright.async_api  # noqa: F401
except Exception:
    async_api = types.ModuleType("playwright.async_api")

    def async_playwright(*_args, **_kwargs):
        raise RuntimeError("playwright is not used by platform-data tests")

    async_api.async_playwright = async_playwright
    package = types.ModuleType("playwright")
    package.async_api = async_api
    sys.modules["playwright"] = package
    sys.modules["playwright.async_api"] = async_api
