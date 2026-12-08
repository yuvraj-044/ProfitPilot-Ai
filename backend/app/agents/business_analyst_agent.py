"""Business Analyst specialist agent definition."""

from app.agents.base_agent import BaseAgent
from app.agents.prompts.agent_prompts import AGENT_PROMPTS

BUSINESS_ANALYST_AGENT = BaseAgent(
    name="business_analyst",
    display_name="Business Analyst Agent",
    description="Overall business performance, period comparisons, cross-domain KPI synthesis, and key business insights.",
    allowed_tools=(
        "get_business_overview",
        "get_business_insights",
        "get_sales_forecast",
        "get_anomalies",
    ),
    system_instruction=AGENT_PROMPTS["business_analyst"],
)
