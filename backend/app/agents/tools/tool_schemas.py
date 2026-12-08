"""Typed schemas and result containers for allowlisted read-only AI tools."""

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ToolDefinition:
    """Metadata and argument schema for an allowlisted read-only tool."""

    name: str
    description: str
    source_layer: str
    allowed_args: tuple[str, ...] = ()


@dataclass
class ToolEvidenceItem:
    """Grounded numerical or structural evidence item returned by Python tools."""

    metric: str
    value: Any
    unit: str | None = None
    dataset_id: int | None = None
    date_range: str | None = None
    applied_filters: dict[str, Any] = field(default_factory=dict)
    source: str = ""


@dataclass
class ToolResult:
    """Structured output returned by any allowlisted tool execution."""

    tool_name: str
    source: str
    dataset_id: int | None
    dataset_name: str | None
    applied_filters: dict[str, Any] = field(default_factory=dict)
    date_range: str | None = None
    data: dict[str, Any] = field(default_factory=dict)
    evidence_items: list[ToolEvidenceItem] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)
