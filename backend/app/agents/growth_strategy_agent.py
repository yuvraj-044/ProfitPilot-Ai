"""Growth Strategy specialist agent definition."""

from app.agents.base_agent import BaseAgent
from app.agents.prompts.agent_prompts import AGENT_PROMPTS

GROWTH_STRATEGY_AGENT = BaseAgent(
    name="growth_strategy",
    display_name="Growth Strategy Agent",
    description="Cross-domain growth levers, margin improvement actions, risks, measurement KPIs, and human-approval steps.",
    allowed_tools=(
        "get_business_overview",
        "get_business_insights",
        "get_finance_summary",
        "get_customer_inactivity_risk",
        "get_reorder_alerts",
        "get_sales_forecast",
    ),
    system_instruction=AGENT_PROMPTS["growth_strategy"],
)
