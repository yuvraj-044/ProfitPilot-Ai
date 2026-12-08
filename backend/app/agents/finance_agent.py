"""Finance specialist agent definition."""

from app.agents.base_agent import BaseAgent
from app.agents.prompts.agent_prompts import AGENT_PROMPTS

FINANCE_AGENT = BaseAgent(
    name="finance",
    display_name="Finance Agent",
    description="Revenue, COGS, gross/net profit, margins, shipping, operating expenses, and discount leakage.",
    allowed_tools=(
        "get_finance_summary",
        "get_expense_breakdown",
        "get_category_performance",
        "get_anomalies",
    ),
    system_instruction=AGENT_PROMPTS["finance"],
)
