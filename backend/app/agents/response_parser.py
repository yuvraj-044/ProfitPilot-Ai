"""Strict validation and safe JSON extraction for Groq model responses."""

import json
import re
from typing import Any

from pydantic import BaseModel, Field, ValidationError

_CODE_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL | re.IGNORECASE)


class AIResponseValidationError(ValueError):
    """Raised when the LLM returns malformed, unparseable, or empty structured output."""


class ParsedRecommendation(BaseModel):
    title: str = Field(min_length=1)
    explanation: str = Field(min_length=1)
    supporting_evidence: str = ""
    expected_direction_of_impact: str = ""
    risks: str = ""
    suggested_next_step: str = "Review and approve with domain owner before taking action."


class ParsedLLMResponse(BaseModel):
    answer: str = Field(min_length=1)
    key_findings: list[str] = Field(default_factory=list)
    recommendations: list[ParsedRecommendation] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


def _extract_json_candidate(raw_text: str) -> dict[str, Any]:
    """Parse JSON safely, handling optional markdown fences or outer prose wrappers."""
    cleaned = (raw_text or "").strip()
    if not cleaned:
        raise AIResponseValidationError("Groq returned an empty response.")

    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    fence_match = _CODE_FENCE_RE.search(cleaned)
    if fence_match:
        inner = fence_match.group(1).strip()
        try:
            parsed = json.loads(inner)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end > start:
        try:
            parsed = json.loads(cleaned[start : end + 1])
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError as exc:
            raise AIResponseValidationError(
                "AI response did not contain valid structured JSON."
            ) from exc

    raise AIResponseValidationError("AI response was not valid JSON.")


def parse_and_validate_llm_output(raw_content: str) -> ParsedLLMResponse:
    """Validate Groq JSON payload strictly without inventing missing content."""
    candidate = _extract_json_candidate(raw_content)

    # Normalize string-only recommendations safely if model emitted strings
    raw_recs = candidate.get("recommendations", [])
    if isinstance(raw_recs, list):
        normalized_recs: list[Any] = []
        for item in raw_recs:
            if isinstance(item, str) and item.strip():
                normalized_recs.append(
                    {
                        "title": item.strip()[:100],
                        "explanation": item.strip(),
                        "supporting_evidence": "See grounded Python evidence section.",
                        "expected_direction_of_impact": "Directional improvement pending review.",
                        "risks": "Requires human validation against current business context.",
                        "suggested_next_step": "Review recommendation before taking action.",
                    }
                )
            elif isinstance(item, dict):
                normalized_recs.append(item)
        candidate["recommendations"] = normalized_recs

    try:
        return ParsedLLMResponse.model_validate(candidate)
    except ValidationError as exc:
        raise AIResponseValidationError(
            f"AI structured response failed validation: {exc.errors()[0].get('msg', 'invalid schema')}"
        ) from exc
