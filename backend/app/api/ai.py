"""FastAPI router exposing Groq-powered multi-agent AI assistant and conversation endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.agents.conversation_manager import (
    ConversationManager,
    ConversationNotFoundError,
)
from app.agents.orchestrator import AIOrchestrator
from app.agents.response_parser import AIResponseValidationError
from app.agents.safety import PromptSecurityError
from app.agents.tools.tool_registry import (
    InvalidToolArgumentsError,
    UnauthorizedToolError,
)
from app.analytics.filters import AnalyticsFilterParams, InvalidFilterError
from app.analytics.preparation import MissingRequiredColumnsError
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.groq_client import GroqClient, GroqClientError, get_groq_client
from app.schemas.ai import (
    AIStatusResponse,
    ChatRequest,
    ChatResponse,
    ConversationDeleteResponse,
    ConversationDetailResponse,
    ConversationListResponse,
)
from app.services.active_dataset_service import (
    ActiveDatasetFileMissingError,
    NoActiveDatasetError,
)
from app.services.csv_parser import CSVParseError

router = APIRouter(prefix="/api/ai", tags=["AI Assistant"])


def get_ai_orchestrator(
    settings: Settings = Depends(get_settings),
    groq_client: GroqClient = Depends(get_groq_client),
) -> AIOrchestrator:
    """Dependency returning configured AIOrchestrator."""
    return AIOrchestrator(settings=settings, groq_client=groq_client)


def get_conversation_manager() -> ConversationManager:
    """Dependency returning ConversationManager."""
    return ConversationManager()


@router.get("/status", response_model=AIStatusResponse, summary="Get AI provider, dataset, and specialist agent readiness")
def get_ai_status(
    db: Session = Depends(get_db),
    orchestrator: AIOrchestrator = Depends(get_ai_orchestrator),
) -> dict[str, Any]:
    return orchestrator.get_ai_status(db)


@router.post("/chat", response_model=ChatResponse, summary="Ask the grounded multi-agent AI business assistant")
async def chat_with_agents(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    orchestrator: AIOrchestrator = Depends(get_ai_orchestrator),
) -> dict[str, Any]:
    filters = (
        AnalyticsFilterParams(
            start_date=payload.filters.start_date,
            end_date=payload.filters.end_date,
            region=payload.filters.region,
            city=payload.filters.city,
            category=payload.filters.category,
            product=payload.filters.product,
            sales_channel=payload.filters.sales_channel,
            customer_segment=payload.filters.customer_segment,
            payment_method=payload.filters.payment_method,
            marketing_campaign=payload.filters.marketing_campaign,
        )
        if payload.filters
        else None
    )

    try:
        return await orchestrator.handle_chat(
            db,
            raw_message=payload.message,
            conversation_id=payload.conversation_id,
            filters=filters,
        )
    except (
        NoActiveDatasetError,
        ActiveDatasetFileMissingError,
        ConversationNotFoundError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    except UnauthorizedToolError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)
        ) from exc
    except (
        PromptSecurityError,
        InvalidFilterError,
        InvalidToolArgumentsError,
        MissingRequiredColumnsError,
        CSVParseError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc
    except AIResponseValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
        ) from exc
    except GroqClientError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get(
    "/conversations",
    response_model=ConversationListResponse,
    summary="List persistent AI conversations",
)
def list_conversations(
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    manager: ConversationManager = Depends(get_conversation_manager),
) -> dict[str, Any]:
    convs = manager.list_conversations(db, limit=limit)
    return {
        "count": len(convs),
        "items": [manager.serialize_conversation_summary(c) for c in convs],
    }


@router.get(
    "/conversations/{conversation_id}",
    response_model=ConversationDetailResponse,
    summary="Get conversation metadata and ordered messages",
)
def get_conversation_detail(
    conversation_id: str,
    db: Session = Depends(get_db),
    manager: ConversationManager = Depends(get_conversation_manager),
) -> dict[str, Any]:
    try:
        conv = manager.get_conversation(db, conversation_id)
    except ConversationNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc

    return {
        "conversation": manager.serialize_conversation_summary(conv),
        "messages": [manager.serialize_message(m) for m in conv.messages],
    }


@router.delete(
    "/conversations/{conversation_id}",
    response_model=ConversationDeleteResponse,
    summary="Delete a persistent AI conversation and its messages",
)
def delete_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
    manager: ConversationManager = Depends(get_conversation_manager),
) -> dict[str, Any]:
    try:
        deleted_uid = manager.delete_conversation(db, conversation_id)
    except ConversationNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    return {
        "success": True,
        "deleted_conversation_id": deleted_uid,
        "message": "Conversation deleted.",
    }
