"""Customer Intelligence specialist agent definition."""

from app.agents.base_agent import BaseAgent
from app.agents.prompts.agent_prompts import AGENT_PROMPTS

CUSTOMER_AGENT = BaseAgent(
    name="customer",
    display_name="Customer Intelligence Agent",
    description="Customer segments, repeat purchase rates, revenue contribution, and rule-based inactivity risk indicators.",
    allowed_tools=(
        "get_customer_summary",
        "get_customer_inactivity_risk",
    ),
    system_instruction=AGENT_PROMPTS["customer"],
)
