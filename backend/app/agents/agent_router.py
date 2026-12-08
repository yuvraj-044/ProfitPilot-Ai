"""Deterministic intent classifier and selective multi-agent router."""

from dataclasses import dataclass

MAX_AGENTS_PER_REQUEST = 3
MAX_TOOLS_PER_REQUEST = 5


@dataclass(frozen=True)
class ToolInvocationSpec:
    agent_name: str
    tool_name: str
    kwargs: dict[str, object]


@dataclass(frozen=True)
class RoutingDecision:
    intent: str
    selected_agents: tuple[str, ...]
    tool_plan: tuple[ToolInvocationSpec, ...]


def route_question(message: str) -> RoutingDecision:
    """Select only the domain-relevant agents and tools needed for a user question."""
    text = message.lower()

    has_finance = any(
        k in text
        for k in (
            "profit",
            "margin",
            "cogs",
            "cost",
            "expense",
            "shipping",
            "discount",
            "leakage",
            "p&l",
            "profitability",
        )
    )
    has_sales = any(
        k in text
        for k in (
            "product",
            "sku",
            "selling",
            "category",
            "categories",
            "region",
            "city",
            "cities",
            "channel",
            "payment",
            "aov",
            "average order",
            "sales trend",
            "revenue",
        )
    )
    has_customer = any(
        k in text
        for k in (
            "customer",
            "inactive",
            "inactivity",
            "churn",
            "retention",
            "repeat",
            "segment",
            "buyer",
        )
    )
    has_inventory = any(
        k in text
        for k in (
            "stock",
            "inventory",
            "reorder",
            "demand",
            "warehouse",
            "employee",
            "staff",
            "operations",
            "workload",
        )
    )
    has_forecast = any(
        k in text for k in ("forecast", "predict", "projection", "future", "next month", "next week")
    )
    has_anomaly = any(k in text for k in ("anomal", "unusual", "outlier", "spike", "suspicious"))
    has_strategy = any(
        k in text
        for k in (
            "improve",
            "grow",
            "growth",
            "recommend",
            "strategy",
            "action",
            "risk",
            "opportunity",
            "opportunities",
            "should i",
            "how can",
            "why did",
        )
    )

    # 1. Pure Inventory / Demand / Operations (check before broad "should i" phrasing)
    if has_inventory and not has_finance and not has_customer and not any(
        k in text for k in ("improve", "growth", "strategy", "business performance")
    ):
        plan: list[ToolInvocationSpec] = [
            ToolInvocationSpec("inventory", "get_inventory_summary", {}),
            ToolInvocationSpec("inventory", "get_reorder_alerts", {}),
        ]
        if has_forecast or "demand" in text:
            plan.append(ToolInvocationSpec("inventory", "get_demand_forecast", {"horizon_weeks": 4}))
        return RoutingDecision(
            intent="inventory_and_operations",
            selected_agents=("inventory",),
            tool_plan=tuple(plan[:MAX_TOOLS_PER_REQUEST]),
        )

    # 2. Focused Strategy / Executive Improvement / Risk Synthesis
    if has_strategy and not (has_customer and not has_finance and not has_sales):
        if has_finance and not has_sales and not has_inventory:
            return RoutingDecision(
                intent="profit_improvement_strategy",
                selected_agents=("finance", "growth_strategy"),
                tool_plan=(
                    ToolInvocationSpec("finance", "get_finance_summary", {}),
                    ToolInvocationSpec("finance", "get_expense_breakdown", {}),
                    ToolInvocationSpec("growth_strategy", "get_business_insights", {}),
                ),
            )
        if has_finance and has_sales:
            return RoutingDecision(
                intent="profit_and_sales_diagnosis",
                selected_agents=("finance", "sales", "growth_strategy"),
                tool_plan=(
                    ToolInvocationSpec("finance", "get_finance_summary", {}),
                    ToolInvocationSpec("sales", "get_category_performance", {}),
                    ToolInvocationSpec("sales", "get_channel_and_payment_mix", {}),
                    ToolInvocationSpec("growth_strategy", "get_business_insights", {}),
                ),
            )
        return RoutingDecision(
            intent="growth_strategy_overview",
            selected_agents=("business_analyst", "growth_strategy"),
            tool_plan=(
                ToolInvocationSpec("business_analyst", "get_business_overview", {}),
                ToolInvocationSpec("growth_strategy", "get_finance_summary", {}),
                ToolInvocationSpec("growth_strategy", "get_reorder_alerts", {}),
                ToolInvocationSpec("growth_strategy", "get_customer_inactivity_risk", {"limit": 15}),
            ),
        )

    # 3. Pure Customer Intelligence / Inactivity Risk
    if has_customer and not has_finance and not has_inventory:
        return RoutingDecision(
            intent="customer_intelligence",
            selected_agents=("customer",),
            tool_plan=(
                ToolInvocationSpec("customer", "get_customer_summary", {}),
                ToolInvocationSpec("customer", "get_customer_inactivity_risk", {"limit": 20}),
            ),
        )

    # 4. Anomaly Check
    if has_anomaly and not has_sales and not has_customer and not has_inventory:
        return RoutingDecision(
            intent="anomaly_investigation",
            selected_agents=("finance", "business_analyst"),
            tool_plan=(
                ToolInvocationSpec("finance", "get_anomalies", {"limit": 15}),
                ToolInvocationSpec("business_analyst", "get_business_overview", {}),
            ),
        )

    # 5. Pure Finance (Net Profit, COGS, Expenses, Discounts)
    if has_finance and not has_customer and not has_inventory and not (
        "product" in text or "region" in text or "city" in text or "channel" in text or "payment" in text
    ):
        return RoutingDecision(
            intent="financial_analysis",
            selected_agents=("finance",),
            tool_plan=(
                ToolInvocationSpec("finance", "get_finance_summary", {}),
                ToolInvocationSpec("finance", "get_expense_breakdown", {}),
                ToolInvocationSpec("finance", "get_category_performance", {}),
            ),
        )

    # 6. Sales Breakdown (Products, Regions, Channels, Payments, Trends, Forecast)
    if has_sales or has_forecast:
        sales_plan: list[ToolInvocationSpec] = [
            ToolInvocationSpec("sales", "get_sales_summary", {}),
        ]
        if any(k in text for k in ("product", "sku", "selling")):
            sales_plan.append(ToolInvocationSpec("sales", "get_top_products", {"sort_by": "revenue", "limit": 10}))
        if any(k in text for k in ("category", "categories")):
            sales_plan.append(ToolInvocationSpec("sales", "get_category_performance", {}))
        if any(k in text for k in ("region", "city", "cities")):
            sales_plan.append(ToolInvocationSpec("sales", "get_region_performance", {}))
        if any(k in text for k in ("channel", "payment")):
            sales_plan.append(ToolInvocationSpec("sales", "get_channel_and_payment_mix", {}))
        if "trend" in text or len(sales_plan) == 1:
            sales_plan.append(ToolInvocationSpec("sales", "get_sales_trends", {"granularity": "monthly"}))
        if has_forecast:
            sales_plan.append(ToolInvocationSpec("sales", "get_sales_forecast", {"horizon": 14}))
        return RoutingDecision(
            intent="sales_analysis",
            selected_agents=("sales",),
            tool_plan=tuple(sales_plan[:MAX_TOOLS_PER_REQUEST]),
        )

    # 7. General Executive / Performance Overview
    return RoutingDecision(
        intent="executive_overview",
        selected_agents=("business_analyst",),
        tool_plan=(
            ToolInvocationSpec("business_analyst", "get_business_overview", {}),
            ToolInvocationSpec("business_analyst", "get_business_insights", {}),
        ),
    )
