"""Sales specialist agent definition."""

from app.agents.base_agent import BaseAgent
from app.agents.prompts.agent_prompts import AGENT_PROMPTS

SALES_AGENT = BaseAgent(
    name="sales",
    display_name="Sales Agent",
    description="Sales trends, top products, category contribution, regional/city sales, channels, payments, and AOV.",
    allowed_tools=(
        "get_sales_summary",
        "get_sales_trends",
        "get_top_products",
        "get_category_performance",
        "get_region_performance",
        "get_channel_and_payment_mix",
        "get_sales_forecast",
    ),
    system_instruction=AGENT_PROMPTS["sales"],
)
