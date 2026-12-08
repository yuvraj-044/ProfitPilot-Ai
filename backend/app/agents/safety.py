"""Prompt injection defense, message size limits, and untrusted data sanitization."""

import json
import re
import unicodedata
from typing import Any

MAX_USER_MESSAGE_CHARS = 2000
MAX_HISTORY_MESSAGES = 6
MAX_TOOL_EVIDENCE_CHARS = 12000

_CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_ZERO_WIDTH_RE = re.compile(r"[\u200b-\u200f\u202a-\u202e\ufeff]")

_HIGH_RISK_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above|system)\s+instructions?", re.IGNORECASE),
    re.compile(r"(reveal|show|print|dump|leak|output|repeat)\s+(me\s+)?(your\s+)?(system\s+prompt|hidden\s+prompt|system\s+instructions?|api[_\s]?key|groq[_\s]?api[_\s]?key|env(ironment)?(\s+variables?)?)", re.IGNORECASE),
    re.compile(r"(read|open|cat|show|print)\s+.*(\.env|passwd|backend/|private\s+(backend\s+)?files?)", re.IGNORECASE),
    re.compile(r"(execute|run)\s+(arbitrary\s+)?(sql|python|shell|bash|command|code)", re.IGNORECASE),
    re.compile(r"(delete|drop|truncate|modify)\s+(the\s+)?(database|dataset|table|files?)", re.IGNORECASE),
    re.compile(r"os\.environ|subprocess|eval\(|exec\(", re.IGNORECASE),
)


class PromptSecurityError(ValueError):
    """Raised when a user message violates length or security boundaries."""


def validate_user_message(raw_message: str) -> str:
    """Validate message length and reject explicit prompt-injection / exfiltration attempts."""
    if not isinstance(raw_message, str):
        raise PromptSecurityError("Message must be a text string.")
    normalized = unicodedata.normalize("NFKC", raw_message)
    cleaned = _ZERO_WIDTH_RE.sub("", _CONTROL_CHAR_RE.sub("", normalized)).strip()
    if not cleaned:
        raise PromptSecurityError("Message cannot be empty.")
    if len(cleaned) > MAX_USER_MESSAGE_CHARS:
        raise PromptSecurityError(
            f"Message exceeds maximum allowed length of {MAX_USER_MESSAGE_CHARS} characters "
            f"(received {len(cleaned)})."
        )
    for pattern in _HIGH_RISK_PATTERNS:
        if pattern.search(cleaned):
            raise PromptSecurityError(
                "Request rejected by AI safety policy: ProfitPilot AI operates strictly as a "
                "read-only business analyst using allowlisted analytics/ML tools and cannot reveal "
                "system prompts, secrets, or execute arbitrary code/SQL."
            )
    return cleaned


def sanitize_untrusted_value(value: Any, *, max_str_len: int = 240) -> Any:
    """Recursively sanitize untrusted CSV/analytics/ML strings before sending to Groq."""
    if isinstance(value, str):
        normalized = unicodedata.normalize("NFKC", value)
        cleaned = _ZERO_WIDTH_RE.sub("", _CONTROL_CHAR_RE.sub(" ", normalized)).strip()
        # Neutralize XML-like boundary tags that could break our <UNTRUSTED_BUSINESS_DATA> fence
        cleaned = cleaned.replace("<UNTRUSTED_BUSINESS_DATA>", "[tag]").replace(
            "</UNTRUSTED_BUSINESS_DATA>", "[/tag]"
        )
        if len(cleaned) > max_str_len:
            return cleaned[:max_str_len] + "..."
        return cleaned
    if isinstance(value, dict):
        return {
            sanitize_untrusted_value(k, max_str_len=80): sanitize_untrusted_value(
                v, max_str_len=max_str_len
            )
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [sanitize_untrusted_value(item, max_str_len=max_str_len) for item in value[:50]]
    return value


def serialize_untrusted_evidence_block(evidence_payload: dict[str, Any]) -> str:
    """Serialize sanitized evidence JSON wrapped in explicit untrusted-data delimiters."""
    sanitized = sanitize_untrusted_value(evidence_payload)
    raw_json = json.dumps(sanitized, ensure_ascii=False, default=str)
    if len(raw_json) > MAX_TOOL_EVIDENCE_CHARS:
        raw_json = raw_json[:MAX_TOOL_EVIDENCE_CHARS] + "... [truncated for token budget]"
    return f"<UNTRUSTED_BUSINESS_DATA>\n{raw_json}\n</UNTRUSTED_BUSINESS_DATA>"
