"""Central AI Orchestrator coordinating routing, grounded tool execution, Groq synthesis, and persistence."""

from typing import Any

from sqlalchemy.orm import Session

from app.agents.agent_registry import get_agent, list_agents
from app.agents.agent_router import (
    MAX_AGENTS_PER_REQUEST,
    MAX_TOOLS_PER_REQUEST,
    route_question,
)
from app.agents.conversation_manager import ConversationManager
from app.agents.prompts.system_prompts import CORE_SYSTEM_PROMPT
from app.agents.response_parser import parse_and_validate_llm_output
from app.agents.safety import (
    MAX_HISTORY_MESSAGES,
    serialize_untrusted_evidence_block,
    validate_user_message,
)
from app.agents.tools.tool_schemas import ToolResult
from app.analytics.filters import AnalyticsFilterParams
from app.core.config import Settings, get_settings
from app.core.groq_client import GroqClient, GroqConfigurationError
from app.services.active_dataset_service import ActiveDatasetService


class AIOrchestrator:
    """Grounded multi-agent orchestrator backed strictly by Phase 5/6 tools and Groq."""

    def __init__(
        self,
        *,
        settings: Settings | None = None,
        groq_client: GroqClient | None = None,
        conversation_manager: ConversationManager | None = None,
        active_dataset_service: ActiveDatasetService | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._groq = groq_client or GroqClient(settings=self._settings)
        self._conversations = conversation_manager or ConversationManager()
        self._active_service = active_dataset_service or ActiveDatasetService()

    def get_ai_status(self, db: Session) -> dict[str, Any]:
        """Return sanitized Groq, dataset, and registered agent readiness without calling Groq."""
        groq_status = self._groq.get_config_status()
        ds_available, ds_detail, dataset = (
            self._active_service.validate_active_dataset_availability(db)
        )
        agents = [
            {
                "name": agent.name,
                "display_name": agent.display_name,
                "description": agent.description,
                "allowed_tools": list(agent.allowed_tools),
            }
            for agent in list_agents()
        ]
        return {
            "ready": bool(groq_status.configured and ds_available),
            "groq": groq_status.model_dump(),
            "active_dataset_available": ds_available,
            "dataset_id": dataset.id if dataset else None,
            "dataset_name": dataset.original_filename if dataset else None,
            "dataset_detail": ds_detail,
            "agents": agents,
        }

    async def handle_chat(
        self,
        db: Session,
        *,
        raw_message: str,
        conversation_id: str | None = None,
        filters: AnalyticsFilterParams | None = None,
    ) -> dict[str, Any]:
        """Execute one grounded multi-agent turn with strict safety, tool verification, and persistence."""
        user_message = validate_user_message(raw_message)

        # Fail clearly before doing anything if Groq is not configured
        groq_status = self._groq.get_config_status()
        if not groq_status.configured:
            raise GroqConfigurationError(groq_status.message)

        # Ensure an active dataset is selected & readable
        dataset, _ = self._active_service.load_active_dataset(db)
        active_filters = filters or AnalyticsFilterParams()

        # Resolve or create isolated conversation
        dataset_switched_note: str | None = None
        if conversation_id:
            conversation = self._conversations.get_conversation(db, conversation_id)
            if (
                conversation.dataset_id is not None
                and conversation.dataset_id != dataset.id
            ):
                prev_label = (
                    conversation.dataset_name_snapshot
                    or f"dataset #{conversation.dataset_id}"
                )
                dataset_switched_note = (
                    f"Active dataset switched during this conversation from '{prev_label}' "
                    f"to '{dataset.original_filename}' (#{dataset.id}); current metrics reflect #{dataset.id}."
                )
                conversation.dataset_id = dataset.id
                conversation.dataset_name_snapshot = dataset.original_filename
        else:
            conversation = self._conversations.create_conversation(
                db,
                initial_question=user_message,
                dataset_id=dataset.id,
                dataset_name=dataset.original_filename,
            )

        trimmed_history = self._conversations.get_trimmed_history(
            db, conversation, max_messages=MAX_HISTORY_MESSAGES
        )

        # Route intent and select only necessary specialist agents & tools
        decision = route_question(user_message)
        selected_agent_keys = decision.selected_agents[:MAX_AGENTS_PER_REQUEST]
        planned_tools = decision.tool_plan[:MAX_TOOLS_PER_REQUEST]

        tool_results: list[ToolResult] = []
        used_agent_names: list[str] = []
        for spec in planned_tools:
            agent = get_agent(spec.agent_name)
            if agent.display_name not in used_agent_names:
                used_agent_names.append(agent.display_name)
            res = agent.run_tool(
                spec.tool_name,
                db=db,
                filters=active_filters,
                kwargs=dict(spec.kwargs),
            )
            tool_results.append(res)

        # Collect authoritative grounded evidence, warnings, limitations, and sources in Python
        evidence_list: list[dict[str, Any]] = []
        sources_list: list[str] = []
        python_limitations: list[str] = []
        raw_tool_data: dict[str, Any] = {}

        for tr in tool_results:
            if tr.source not in sources_list:
                sources_list.append(tr.source)
            for item in tr.evidence_items:
                evidence_list.append(
                    {
                        "metric": item.metric,
                        "value": item.value,
                        "unit": item.unit,
                        "dataset_id": item.dataset_id,
                        "date_range": item.date_range,
                        "applied_filters": item.applied_filters,
                        "source": item.source,
                    }
                )
            for lim in [*tr.limitations, *tr.warnings]:
                if lim and lim not in python_limitations:
                    python_limitations.append(lim)
            raw_tool_data[tr.tool_name] = {
                "source": tr.source,
                "dataset_id": tr.dataset_id,
                "dataset_name": tr.dataset_name,
                "date_range": tr.date_range,
                "applied_filters": tr.applied_filters,
                "data": tr.data,
                "warnings": tr.warnings,
            }

        # Compose Groq messages separating trusted instructions from untrusted evidence
        agent_instructions = "\n".join(
            f"- {get_agent(k).system_instruction}" for k in selected_agent_keys
        )
        evidence_block = serialize_untrusted_evidence_block(
            {
                "active_dataset_id": dataset.id,
                "active_dataset_name": dataset.original_filename,
                "intent": decision.intent,
                "tool_outputs": raw_tool_data,
            }
        )

        messages: list[dict[str, str]] = [
            {
                "role": "system",
                "content": f"{CORE_SYSTEM_PROMPT}\n\nSELECTED SPECIALIST AGENTS:\n{agent_instructions}",
            },
            *trimmed_history,
            {
                "role": "user",
                "content": (
                    f"User Question: {user_message}\n\n"
                    f"Authoritative Python Analytics & ML Data:\n{evidence_block}"
                ),
            },
        ]

        llm_raw = await self._groq.chat_completion(
            messages,
            temperature=0.15,
            max_tokens=1100,
            response_format={"type": "json_object"},
        )
        parsed = parse_and_validate_llm_output(llm_raw["content"])

        merged_limitations = list(parsed.limitations)
        if dataset_switched_note:
            merged_limitations.insert(0, dataset_switched_note)
        for lim in python_limitations:
            if lim not in merged_limitations:
                merged_limitations.append(lim)

        recommendations_payload = [rec.model_dump() for rec in parsed.recommendations]
        requires_approval = len(recommendations_payload) > 0

        # Persist user message and assistant structured message only after validation passes
        self._conversations.append_message(
            db,
            conversation,
            role="user",
            content=user_message,
            intent=decision.intent,
        )
        assistant_msg = self._conversations.append_message(
            db,
            conversation,
            role="assistant",
            content=parsed.answer,
            intent=decision.intent,
            agents_used=used_agent_names,
            structured_payload={
                "key_findings": parsed.key_findings,
                "evidence": evidence_list,
                "recommendations": recommendations_payload,
                "limitations": merged_limitations,
                "sources": sources_list,
                "requires_human_approval": requires_approval,
            },
        )

        return {
            "conversation_id": conversation.conversation_uid,
            "message_id": assistant_msg.message_uid,
            "answer": parsed.answer,
            "intent": decision.intent,
            "agents_used": used_agent_names,
            "key_findings": parsed.key_findings,
            "evidence": evidence_list,
            "recommendations": recommendations_payload,
            "limitations": merged_limitations,
            "sources": sources_list,
            "requires_human_approval": requires_approval,
            "model_used": llm_raw.get("model"),
            "created_at": assistant_msg.created_at.isoformat(),
        }
