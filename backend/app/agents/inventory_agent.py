"""Inventory & Operations specialist agent definition."""

from app.agents.base_agent import BaseAgent
from app.agents.prompts.agent_prompts import AGENT_PROMPTS

INVENTORY_AGENT = BaseAgent(
    name="inventory",
    display_name="Inventory & Operations Agent",
    description="Stock-on-hand snapshots, reorder watchlist SKUs, weekly SKU demand forecasts, and operational workload.",
    allowed_tools=(
        "get_inventory_summary",
        "get_reorder_alerts",
        "get_demand_forecast",
    ),
    system_instruction=AGENT_PROMPTS["inventory"],
)
