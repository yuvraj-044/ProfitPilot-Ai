"""Central registry of all 6 ProfitPilot AI specialist agents."""

from app.agents.base_agent import BaseAgent
from app.agents.business_analyst_agent import BUSINESS_ANALYST_AGENT
from app.agents.customer_agent import CUSTOMER_AGENT
from app.agents.finance_agent import FINANCE_AGENT
from app.agents.growth_strategy_agent import GROWTH_STRATEGY_AGENT
from app.agents.inventory_agent import INVENTORY_AGENT
from app.agents.sales_agent import SALES_AGENT

AGENT_REGISTRY: dict[str, BaseAgent] = {
    BUSINESS_ANALYST_AGENT.name: BUSINESS_ANALYST_AGENT,
    FINANCE_AGENT.name: FINANCE_AGENT,
    SALES_AGENT.name: SALES_AGENT,
    CUSTOMER_AGENT.name: CUSTOMER_AGENT,
    INVENTORY_AGENT.name: INVENTORY_AGENT,
    GROWTH_STRATEGY_AGENT.name: GROWTH_STRATEGY_AGENT,
}


def get_agent(name: str) -> BaseAgent:
    """Return specialist agent definition by key."""
    if name not in AGENT_REGISTRY:
        raise KeyError(f"Unknown agent '{name}'.")
    return AGENT_REGISTRY[name]


def list_agents() -> list[BaseAgent]:
    """Return ordered list of all 6 registered specialist agents."""
    return list(AGENT_REGISTRY.values())
