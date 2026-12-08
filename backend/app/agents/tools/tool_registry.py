"""Restricted allowlist tool registry enforcing read-only access and argument validation."""

from collections.abc import Callable
from typing import Any

from sqlalchemy.orm import Session

from app.agents.tools.analytics_tools import (
    tool_get_business_insights,
    tool_get_business_overview,
    tool_get_category_performance,
    tool_get_channel_and_payment_mix,
    tool_get_customer_summary,
    tool_get_expense_breakdown,
    tool_get_finance_summary,
    tool_get_inventory_summary,
    tool_get_region_performance,
    tool_get_reorder_alerts,
    tool_get_sales_summary,
    tool_get_sales_trends,
    tool_get_top_products,
)
from app.agents.tools.ml_tools import (
    tool_get_anomalies,
    tool_get_customer_inactivity_risk,
    tool_get_demand_forecast,
    tool_get_sales_forecast,
)
from app.agents.tools.tool_schemas import ToolDefinition, ToolResult
from app.analytics.filters import AnalyticsFilterParams

ToolHandler = Callable[..., ToolResult]


class UnauthorizedToolError(PermissionError):
    """Raised when a tool outside the read-only allowlist is requested."""


class InvalidToolArgumentsError(ValueError):
    """Raised when unexpected or invalid arguments are passed to an allowlisted tool."""


TOOL_REGISTRY: dict[str, tuple[ToolDefinition, ToolHandler]] = {
    "get_business_overview": (
        ToolDefinition(
            name="get_business_overview",
            description="Fetch authoritative executive KPIs, period comparisons, category/region mixes, and insights.",
            source_layer="Phase 5 Analytics",
            allowed_args=("granularity",),
        ),
        tool_get_business_overview,
    ),
    "get_sales_summary": (
        ToolDefinition(
            name="get_sales_summary",
            description="Fetch high-level sales KPIs (revenue, orders, units, AOV, ASP, average discount).",
            source_layer="Phase 5 Analytics",
        ),
        tool_get_sales_summary,
    ),
    "get_sales_trends": (
        ToolDefinition(
            name="get_sales_trends",
            description="Fetch time-series sales trends at daily, weekly, monthly, or quarterly granularity.",
            source_layer="Phase 5 Analytics",
            allowed_args=("granularity",),
        ),
        tool_get_sales_trends,
    ),
    "get_top_products": (
        ToolDefinition(
            name="get_top_products",
            description="Fetch top-performing SKUs ranked by revenue, profit, or units_sold.",
            source_layer="Phase 5 Analytics",
            allowed_args=("sort_by", "limit"),
        ),
        tool_get_top_products,
    ),
    "get_category_performance": (
        ToolDefinition(
            name="get_category_performance",
            description="Fetch category revenue, COGS, gross profit, net profit, and margins.",
            source_layer="Phase 5 Analytics",
        ),
        tool_get_category_performance,
    ),
    "get_region_performance": (
        ToolDefinition(
            name="get_region_performance",
            description="Fetch region and top city performance along with missing city/region counts.",
            source_layer="Phase 5 Analytics",
        ),
        tool_get_region_performance,
    ),
    "get_channel_and_payment_mix": (
        ToolDefinition(
            name="get_channel_and_payment_mix",
            description="Fetch sales channel profitability and payment method distribution.",
            source_layer="Phase 5 Analytics",
        ),
        tool_get_channel_and_payment_mix,
    ),
    "get_finance_summary": (
        ToolDefinition(
            name="get_finance_summary",
            description="Fetch P&L summary, margins, category/region profit, and discount bucket breakdown.",
            source_layer="Phase 5 Analytics",
        ),
        tool_get_finance_summary,
    ),
    "get_expense_breakdown": (
        ToolDefinition(
            name="get_expense_breakdown",
            description="Fetch COGS, shipping cost, and operating expense breakdown vs revenue.",
            source_layer="Phase 5 Analytics",
        ),
        tool_get_expense_breakdown,
    ),
    "get_customer_summary": (
        ToolDefinition(
            name="get_customer_summary",
            description="Fetch unique customer count, repeat rate, and segment metrics.",
            source_layer="Phase 5 Analytics",
        ),
        tool_get_customer_summary,
    ),
    "get_inventory_summary": (
        ToolDefinition(
            name="get_inventory_summary",
            description="Fetch point-in-time inventory snapshot indicators and operational employee summaries.",
            source_layer="Phase 5 Analytics",
        ),
        tool_get_inventory_summary,
    ),
    "get_reorder_alerts": (
        ToolDefinition(
            name="get_reorder_alerts",
            description="Fetch SKUs at, below, or near reorder_level in latest transaction snapshots.",
            source_layer="Phase 5 Analytics",
        ),
        tool_get_reorder_alerts,
    ),
    "get_business_insights": (
        ToolDefinition(
            name="get_business_insights",
            description="Fetch deterministic rule-based business insights and evidence.",
            source_layer="Phase 5 Analytics",
        ),
        tool_get_business_insights,
    ),
    "get_customer_inactivity_risk": (
        ToolDefinition(
            name="get_customer_inactivity_risk",
            description="Fetch rule-based customer inactivity risk tiers and gap percentiles (not verified churn).",
            source_layer="Phase 6 ML",
            allowed_args=("limit",),
        ),
        tool_get_customer_inactivity_risk,
    ),
    "get_sales_forecast": (
        ToolDefinition(
            name="get_sales_forecast",
            description="Fetch persisted ML sales revenue forecast predictions and holdout evaluation.",
            source_layer="Phase 6 ML",
            allowed_args=("horizon",),
        ),
        tool_get_sales_forecast,
    ),
    "get_anomalies": (
        ToolDefinition(
            name="get_anomalies",
            description="Fetch persisted Isolation Forest unusual business observations.",
            source_layer="Phase 6 ML",
            allowed_args=("limit",),
        ),
        tool_get_anomalies,
    ),
    "get_demand_forecast": (
        ToolDefinition(
            name="get_demand_forecast",
            description="Fetch persisted weekly SKU unit demand forecasts vs 4-week baseline.",
            source_layer="Phase 6 ML",
            allowed_args=("horizon_weeks",),
        ),
        tool_get_demand_forecast,
    ),
}


def list_allowlisted_tools() -> list[ToolDefinition]:
    """Return metadata definitions of all registered read-only tools."""
    return [entry[0] for entry in TOOL_REGISTRY.values()]


def execute_allowlisted_tool(
    tool_name: str,
    *,
    db: Session,
    filters: AnalyticsFilterParams,
    allowed_for_agent: tuple[str, ...] | None = None,
    kwargs: dict[str, Any] | None = None,
) -> ToolResult:
    """Execute an allowlisted read-only tool after strict permission and argument checks."""
    if tool_name not in TOOL_REGISTRY:
        raise UnauthorizedToolError(
            f"Tool '{tool_name}' is not in the read-only ProfitPilot AI tool allowlist."
        )
    if allowed_for_agent is not None and tool_name not in allowed_for_agent:
        raise UnauthorizedToolError(
            f"Tool '{tool_name}' is not permitted for the selected specialist agent."
        )

    definition, handler = TOOL_REGISTRY[tool_name]
    call_kwargs = dict(kwargs or {})
    unexpected_keys = set(call_kwargs.keys()) - set(definition.allowed_args)
    if unexpected_keys:
        raise InvalidToolArgumentsError(
            f"Unsupported argument(s) for tool '{tool_name}': {sorted(unexpected_keys)}."
        )

    return handler(db, filters, **call_kwargs)
