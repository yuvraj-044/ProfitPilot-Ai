"""Base specification and domain-scoped execution wrapper for specialist agents."""

from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from app.agents.tools.tool_registry import execute_allowlisted_tool
from app.agents.tools.tool_schemas import ToolResult
from app.analytics.filters import AnalyticsFilterParams


@dataclass(frozen=True)
class BaseAgent:
    """Declarative specialist agent constrained to an explicit read-only tool allowlist."""

    name: str
    display_name: str
    description: str
    allowed_tools: tuple[str, ...]
    system_instruction: str

    def run_tool(
        self,
        tool_name: str,
        *,
        db: Session,
        filters: AnalyticsFilterParams,
        kwargs: dict[str, Any] | None = None,
    ) -> ToolResult:
        """Execute a tool strictly within this agent's allowlist."""
        return execute_allowlisted_tool(
            tool_name,
            db=db,
            filters=filters,
            allowed_for_agent=self.allowed_tools,
            kwargs=kwargs,
        )
