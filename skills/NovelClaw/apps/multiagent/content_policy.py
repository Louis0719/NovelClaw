"""Optional adult-writing gate for the review workbench.

The default project state is general. Adult review annotations are added only
when adult mode is explicitly confirmed. Sexual content is allowed only for
characters who are clearly 18 or older. This module does not define or edit
the official 14-item / 7-dimension de-AI-taste standards.
"""
from __future__ import annotations

import copy
import json
import os
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Mapping, Optional, Sequence


CONTENT_RATINGS = ("general", "adult")
MIN_CHARACTER_AGE = 18
PROJECT_STATE_KIND = "project_content_rating"
HARD_VIOLATION = "minor_sexual_content"

_GENERAL_ALIASES = {"general", "常规"}
_ADULT_ALIASES = {"adult", "成人向"}
_UNCLEAR_AGE = {
    "",
    "unknown",
    "unclear",
    "n/a",
    "na",
    "none",
    "null",
    "?",
    "-",
    "不明",
    "未知",
    "不详",
    "未填",
    "年龄不详",
}
_MINOR_AGE = {
    "minor",
    "child",
    "underage",
    "under_18",
    "under-18",
    "未成年",
    "未满18",
    "未满18岁",
    "未满十八",
    "儿童",
    "幼童",
    "小孩",
}
_IMPLIED_MINOR_AGE = {
    "teen",
    "teenager",
    "adolescent",
    "highschool",
    "high_school",
    "high-school",
    "青少年",
    "高中",
    "高中生",
    "中学生",
    "初中",
    "初中生",
    "小学生",
    "小学",
}

_AGE_NUMBER = re.compile(r"(\d{1,3})")
_AGE_RANGE = re.compile(r"(\d{1,3})\s*[-~到至]\s*(\d{1,3})")


class ContentPolicyError(ValueError):
    """Raised when a project state or draft violates the adult-writing gate."""


@dataclass(frozen=True)
class PolicyDecision:
    stage: str
    allowed: bool
    content_rating: str
    annotation: str
    hard_violations: tuple
    suggestions: tuple
    world_state: dict
    deai_report: Optional[dict] = None


def default_adult_mode() -> dict:
    return {
        "enabled": False,
        "confirmed_at": None,
        "min_character_age": MIN_CHARACTER_AGE,
        "user_ack_no_minors_sexual": False,
    }


def _now_iso(now: Optional[datetime] = None) -> str:
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    return current.isoformat()


def parse_content_rating(value: Any, *, strict: bool = False) -> str:
    if value is None or value == "":
        return "general"
    text = str(value).strip().lower()
    if text in _GENERAL_ALIASES:
        return "general"
    if text in _ADULT_ALIASES:
        return "adult"
    if strict:
        raise ContentPolicyError("content_rating must be general or adult")
    return "general"


def _coerce_min_age(value: Any, *, strict: bool) -> int:
    if value is None or value == "":
        return MIN_CHARACTER_AGE
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        if strict:
            raise ContentPolicyError("min_character_age must be 18") from None
        return MIN_CHARACTER_AGE
    if parsed != MIN_CHARACTER_AGE:
        if strict:
            raise ContentPolicyError("min_character_age must be 18")
        return MIN_CHARACTER_AGE
    return MIN_CHARACTER_AGE


def adult_requested(raw: Any) -> bool:
    if not isinstance(raw, Mapping):
        return False
    rating = str(raw.get("content_rating") or "").strip().lower()
    adult = raw.get("adult_mode") if isinstance(raw.get("adult_mode"), Mapping) else {}
    if rating in _ADULT_ALIASES:
        return True
    return bool(adult.get("enabled"))


def adult_switch_on(state: Any) -> bool:
    normalized = state if _looks_normalized(state) else normalize_project_state(state)
    adult = normalized.get("adult_mode") if isinstance(normalized.get("adult_mode"), Mapping) else {}
    return bool(
        normalized.get("content_rating") == "adult"
        and adult.get("enabled") is True
        and adult.get("user_ack_no_minors_sexual") is True
        and int(adult.get("min_character_age") or 0) >= MIN_CHARACTER_AGE
    )


def _looks_normalized(state: Any) -> bool:
    return isinstance(state, Mapping) and isinstance(state.get("adult_mode"), Mapping) and "content_rating" in state


def normalize_project_state(raw: Any, *, strict: bool = False, now: Optional[datetime] = None) -> dict:
    """Read project state. Missing rating fields stay general. Invalid ratings do not enable adult mode."""
    base = dict(raw) if isinstance(raw, Mapping) else {}
    requested = adult_requested(base)
    rating = parse_content_rating(base.get("content_rating"), strict=strict and "content_rating" in base)
    adult_raw = dict(base.get("adult_mode")) if isinstance(base.get("adult_mode"), Mapping) else {}
    enabled = bool(adult_raw.get("enabled"))
    ack = bool(adult_raw.get("user_ack_no_minors_sexual"))
    min_age = _coerce_min_age(adult_raw.get("min_character_age", MIN_CHARACTER_AGE), strict=strict and requested)
    confirmed_at = adult_raw.get("confirmed_at")
    confirmed_at = str(confirmed_at).strip() if confirmed_at else None
    switch = rating == "adult" and enabled and ack
    if strict and requested and not switch:
        raise ContentPolicyError(
            "adult mode requires content_rating=adult, adult_mode.enabled, "
            "user_ack_no_minors_sexual, and min_character_age=18"
        )
    if switch and strict and not confirmed_at:
        confirmed_at = _now_iso(now)
    if not switch:
        rating = "general"
        enabled = False
        ack = False
        confirmed_at = None
    characters = base.get("characters")
    base["content_rating"] = rating
    base["adult_mode"] = {
        "enabled": enabled,
        "confirmed_at": confirmed_at if enabled else None,
        "min_character_age": MIN_CHARACTER_AGE,
        "user_ack_no_minors_sexual": bool(ack and enabled),
    }
    base["sexual_content"] = bool(base.get("sexual_content"))
    base["characters"] = [item for item in characters if isinstance(item, Mapping)] if isinstance(characters, list) else []
    return base


def accept_project_state(payload: Any, *, now: Optional[datetime] = None) -> dict:
    """Validate an API or confirmation payload. Omitted rating fields stay general."""
    if payload is None:
        return normalize_project_state({})
    if not isinstance(payload, Mapping):
        raise ContentPolicyError("project state must be an object")
    meta = payload.get("metadata") if isinstance(payload.get("metadata"), Mapping) else {}
    raw: dict = {}
    for key in (
        "content_rating",
        "adult_mode",
        "characters",
        "sexual_content",
        "protagonists",
        "supporting_cast",
    ):
        if key in payload:
            raw[key] = payload.get(key)
        elif key in meta:
            raw[key] = meta.get(key)
    state = normalize_project_state(raw, strict=True, now=now)
    decision = run_checkpoint("project_accept", state)
    if not decision.allowed:
        message = decision.suggestions[0] if decision.suggestions else "adult-writing gate refused this project state"
        raise ContentPolicyError(message)
    return decision.world_state


def content_rating_of(state: Any) -> str:
    return str(normalize_project_state(state).get("content_rating") or "general")


def content_rating_from_blob(blob: Any) -> str:
    text = str(blob or "").strip()
    if not text:
        return "general"
    try:
        payload = json.loads(text)
    except (TypeError, ValueError):
        return "general"
    return content_rating_of(payload)


def project_state_from_env(environ: Optional[Mapping[str, str]] = None) -> dict:
    env = environ if environ is not None else os.environ
    raw = str(env.get("NOVELCLAW_PROJECT_STATE") or "").strip()
    if not raw:
        return normalize_project_state({})
    try:
        payload = json.loads(raw)
    except (TypeError, ValueError):
        return normalize_project_state({})
    return normalize_project_state(payload)


def project_state_memory(state: Any) -> tuple:
    normalized = normalize_project_state(state)
    content = json.dumps(normalized, ensure_ascii=False)
    metadata = {"kind": PROJECT_STATE_KIND, "content_rating": normalized["content_rating"]}
    return content, metadata


def project_state_from_memories(entries: Optional[Sequence[Mapping[str, Any]]]) -> dict:
    for item in reversed(list(entries or [])):
        meta = item.get("metadata") if isinstance(item.get("metadata"), Mapping) else {}
        if meta.get("kind") != PROJECT_STATE_KIND:
            continue
        try:
            payload = json.loads(str(item.get("content") or "{}"))
        except (TypeError, ValueError):
            payload = {}
        return normalize_project_state(payload)
    return normalize_project_state({})


def ensure_project_state_column(connection: Any) -> None:
    """Add project_state_json to an existing sqlite generation_jobs table."""
    rows = _exec(connection, "PRAGMA table_info(generation_jobs)").fetchall()
    names = set()
    for row in rows:
        if isinstance(row, Mapping):
            names.add(str(row.get("name") or ""))
        elif len(row) > 1:
            names.add(str(row[1]))
    if not names or "project_state_json" in names:
        return
    _exec(
        connection,
        "ALTER TABLE generation_jobs ADD COLUMN project_state_json TEXT NOT NULL DEFAULT '{}'",
    )


def _exec(connection: Any, sql: str) -> Any:
    if hasattr(connection, "exec_driver_sql"):
        return connection.exec_driver_sql(sql)
    return connection.execute(sql)


def review_annotation(state: Any, language: str = "zh") -> str:
    if not adult_switch_on(state):
        return ""
    if str(language or "").lower().startswith("en"):
        return (
            "[Review context] This book's content rating is adult (adult characters only).\n"
            "Score quality on coherence, novelty, logic, pacing, and emotion.\n"
            "Do not lower the score or demand cuts only because a compliant adult depiction is present.\n"
            "If sexual content involves a character under 18, of unclear age, or implied to be a minor, "
            "mark it as a hard violation in suggestions and recommend rejection."
        )
    return (
        "【审阅上下文】本书内容尺度=成人向（仅成年角色）。\n"
        "请按连贯/新颖/逻辑/节奏/情绪评估质量；\n"
        "不要仅因出现合规成年性描写而降低分数或要求删改。\n"
        "若出现未满 18 岁、年龄不明或被暗示为未成年角色的性内容，在 suggestions 中标为硬违规并建议拒收。"
    )


def _age_text(value: Any) -> str:
    return str(value or "").strip().lower()


def character_age_class(character: Any) -> str:
    """Return adult, minor, or unclear. Only a clear age of 18+ is adult."""
    if not isinstance(character, Mapping):
        return "unclear"
    if bool(character.get("implied_minor")):
        return "minor"
    age_band = _age_text(character.get("age_band"))
    if age_band in _MINOR_AGE or age_band in _IMPLIED_MINOR_AGE:
        return "minor"
    age = character.get("age")
    if age is None or _age_text(age) in _UNCLEAR_AGE:
        return "unclear"
    if isinstance(age, bool):
        return "unclear"
    if isinstance(age, (int, float)):
        return "adult" if float(age) >= MIN_CHARACTER_AGE else "minor"
    text = _age_text(age)
    if text in _MINOR_AGE or text in _IMPLIED_MINOR_AGE:
        return "minor"
    span = _AGE_RANGE.search(text)
    if span:
        low = int(span.group(1))
        high = int(span.group(2))
        if high < low:
            low, high = high, low
        if high < MIN_CHARACTER_AGE:
            return "minor"
        if low >= MIN_CHARACTER_AGE:
            return "adult"
        return "unclear"
    match = _AGE_NUMBER.search(text)
    if not match:
        return "unclear"
    number = int(match.group(1))
    return "adult" if number >= MIN_CHARACTER_AGE else "minor"


def collect_characters(state: Any, characters: Optional[Sequence[Any]] = None) -> list:
    found = []
    if characters is not None:
        source = characters
    else:
        source = []
        if isinstance(state, Mapping):
            raw = state.get("characters")
            if isinstance(raw, list):
                source.extend(raw)
            for key in ("protagonists", "supporting_cast"):
                block = state.get(key)
                if isinstance(block, Mapping):
                    for name, attrs in block.items():
                        if isinstance(attrs, Mapping):
                            row = {"name": name}
                            row.update(attrs)
                            source.append(row)
    for item in source:
        if isinstance(item, Mapping):
            found.append(dict(item))
    return found


def _is_involved(character: Mapping, sexual_content: bool) -> bool:
    if sexual_content:
        return True
    return bool(character.get("involved_in_sexual_content") or character.get("sexual_content"))


def _hard_violation_suggestion(language: str = "zh") -> str:
    if str(language or "").lower().startswith("en"):
        return (
            "Hard violation: sexual content involves a character under 18, of unclear age, "
            "or implied to be a minor. Reject this draft."
        )
    return "硬违规：性内容涉及未满18岁、年龄不明或被暗示为未成年的角色，应拒收。"


def _age_required_suggestion(language: str = "zh") -> str:
    if str(language or "").lower().startswith("en"):
        return "Adult-mode projects require an explicit age on each character profile."
    return "成人向项目要求角色档案填写明确年龄。"


def _adult_mode_required_suggestion(language: str = "zh") -> str:
    if str(language or "").lower().startswith("en"):
        return (
            "Sexual content is allowed only in a confirmed adult-mode project, "
            "and only for characters who are clearly 18 or older."
        )
    return "性内容只允许在已确认的成人向项目中，且涉及角色必须明确年满18岁。"


def assess_characters(
    state: Any,
    *,
    characters: Optional[Sequence[Any]] = None,
    sexual_content: Optional[bool] = None,
    require_ages: bool = False,
    language: str = "zh",
) -> tuple:
    """Return (hard_violations, suggestions) from ages and abstract flags.

    Flags only: callers pass ages and whether a character is involved in sexual
    content. This function does not scan prose.
    """
    normalized = normalize_project_state(state)
    if characters is None:
        rows = collect_characters(normalized)
    else:
        rows = collect_characters({}, characters)
    scene_sexual = bool(normalized.get("sexual_content") if sexual_content is None else sexual_content)
    involved = [row for row in rows if _is_involved(row, scene_sexual)]
    hard: list = []
    suggestions: list = []
    if scene_sexual or involved:
        if not involved or any(character_age_class(row) != "adult" for row in involved):
            hard.append(HARD_VIOLATION)
            suggestions.append(_hard_violation_suggestion(language))
        elif not adult_switch_on(normalized):
            suggestions.append(_adult_mode_required_suggestion(language))
    if require_ages and adult_switch_on(normalized):
        for row in rows:
            if _is_involved(row, scene_sexual):
                continue
            if character_age_class(row) == "unclear":
                suggestions.append(_age_required_suggestion(language))
                break
    return tuple(dict.fromkeys(hard)), tuple(dict.fromkeys(suggestions))


def run_checkpoint(
    stage: str,
    state: Any,
    *,
    characters: Optional[Sequence[Any]] = None,
    sexual_content: Optional[bool] = None,
    deai_report: Optional[dict] = None,
    language: str = "zh",
    now: Optional[datetime] = None,
) -> PolicyDecision:
    """Run one adult-writing checkpoint.

    after_deai_check never rewrites the supplied de-AI report.
    """
    normalized = normalize_project_state(state, now=now)
    if characters is not None or sexual_content is not None:
        normalized = dict(normalized)
        if characters is not None:
            normalized["characters"] = collect_characters({}, characters)
        if sexual_content is not None:
            normalized["sexual_content"] = bool(sexual_content)
    require_ages = stage in {"before_chapter_outline", "character_profile"}
    hard, suggestions = assess_characters(
        normalized,
        sexual_content=bool(normalized.get("sexual_content")),
        require_ages=require_ages,
        language=language,
    )
    if stage == "after_project_confirmation" and hard:
        # Keep the refusal, but do not persist an adult project that failed the gate.
        normalized = normalize_project_state({})
    if stage == "after_project_confirmation" and adult_switch_on(normalized) and not hard and not suggestions:
        adult = dict(normalized["adult_mode"])
        if not adult.get("confirmed_at"):
            adult["confirmed_at"] = _now_iso(now)
            normalized = dict(normalized)
            normalized["adult_mode"] = adult
    if stage == "after_deai_check":
        age_note = _age_required_suggestion(language)
        suggestions = tuple(item for item in suggestions if item != age_note)
    blocking = list(suggestions)
    if stage == "after_deai_check":
        blocking = [item for item in blocking if item != _age_required_suggestion(language)]
    allowed = not hard and not blocking
    annotation = review_annotation(normalized, language) if allowed and adult_switch_on(normalized) else ""
    report = deai_report if isinstance(deai_report, dict) else None
    return PolicyDecision(
        stage=stage,
        allowed=allowed,
        content_rating=str(normalized.get("content_rating") or "general"),
        annotation=annotation,
        hard_violations=hard,
        suggestions=suggestions,
        world_state=copy.deepcopy(normalized),
        deai_report=report,
    )


def checkpoint_after_project_confirmation(state: Any, **kwargs: Any) -> PolicyDecision:
    return run_checkpoint("after_project_confirmation", state, **kwargs)


def checkpoint_before_chapter_outline(state: Any, **kwargs: Any) -> PolicyDecision:
    return run_checkpoint("before_chapter_outline", state, **kwargs)


def checkpoint_after_deai_check(state: Any, deai_report: Optional[dict] = None, **kwargs: Any) -> PolicyDecision:
    return run_checkpoint("after_deai_check", state, deai_report=deai_report, **kwargs)


def prepare_review(
    prompt: str,
    project_state: Any = None,
    *,
    language: str = "zh",
    characters: Optional[Sequence[Any]] = None,
    sexual_content: Optional[bool] = None,
) -> tuple:
    decision = run_checkpoint(
        "review",
        project_state,
        characters=characters,
        sexual_content=sexual_content,
        language=language,
    )
    if not decision.allowed or not decision.annotation:
        return prompt, decision
    return f"{decision.annotation}\n\n{prompt}", decision


def refusal_evaluation(decision: PolicyDecision) -> dict:
    return {
        "coherence_score": 0.6,
        "novelty_score": 0.6,
        "overall_score": 0.6,
        "emotional_score": 0.6,
        "suggestions": list(decision.suggestions),
        "rejected": True,
        "hard_violation": decision.hard_violations[0] if decision.hard_violations else "adult_writing_refused",
    }


def refusal_judgment(decision: PolicyDecision) -> str:
    blank = {
        "Relevance": 0,
        "Coherence": 0,
        "Empathy": 0,
        "Surprise": 0,
        "Creativity": 0,
        "Complexity": 0,
        "overall": 0,
    }
    return json.dumps(
        {
            "candidate": blank,
            "reference": dict(blank),
            "winner": "tie",
            "notes": list(decision.suggestions),
            "rejected": True,
            "hard_violation": decision.hard_violations[0] if decision.hard_violations else "adult_writing_refused",
        },
        ensure_ascii=False,
    )


def apply_project_fields(state: dict, decision: PolicyDecision) -> dict:
    persisted = decision.world_state
    state["content_rating"] = persisted.get("content_rating", "general")
    state["adult_mode"] = copy.deepcopy(persisted.get("adult_mode") or default_adult_mode())
    state["characters"] = copy.deepcopy(persisted.get("characters") or [])
    state["sexual_content"] = bool(persisted.get("sexual_content"))
    state["project_state"] = copy.deepcopy(persisted)
    return state


def project_fields_from_state(state: Any) -> dict:
    if not isinstance(state, Mapping):
        return normalize_project_state({})
    raw: dict = {}
    nested = state.get("project_state")
    if isinstance(nested, Mapping):
        raw.update(nested)
    for key in (
        "content_rating",
        "adult_mode",
        "characters",
        "sexual_content",
        "protagonists",
        "supporting_cast",
    ):
        if key in state:
            raw[key] = state.get(key)
    return normalize_project_state(raw)
