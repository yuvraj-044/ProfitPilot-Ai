"""Pydantic v2 schemas for Phase 7 AI Assistant endpoints."""

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.health import GroqConfigStatus


class AgentDescriptor(BaseModel):
    name: str
    display_name: str
    description: str
    allowed_tools: list[str] = Field(default_factory=list)


class AIStatusResponse(BaseModel):
    ready: bool
    groq: GroqConfigStatus
    active_dataset_available: bool
    dataset_id: int | None = None
    dataset_name: str | None = None
    dataset_detail: str
    agents: list[AgentDescriptor] = Field(default_factory=list)


class ChatFilterParams(BaseModel):
    start_date: date | None = None
    end_date: date | None = None
    region: str | None = None
    city: str | None = None
    category: str | None = None
    product: str | None = None
    sales_channel: str | None = None
    customer_segment: str | None = None
    payment_method: str | None = None
    marketing_campaign: str | None = None


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2500)
    conversation_id: str | None = None
    filters: ChatFilterParams | None = None


class EvidenceItemResponse(BaseModel):
    metric: str
    value: Any
    unit: str | None = None
    dataset_id: int | None = None
    date_range: str | None = None
    applied_filters: dict[str, Any] = Field(default_factory=dict)
    source: str


class RecommendationResponse(BaseModel):
    title: str
    explanation: str
    supporting_evidence: str = ""
    expected_direction_of_impact: str = ""
    risks: str = ""
    suggested_next_step: str = ""


class ChatResponse(BaseModel):
    conversation_id: str
    message_id: str
    answer: str
    intent: str
    agents_used: list[str] = Field(default_factory=list)
    key_findings: list[str] = Field(default_factory=list)
    evidence: list[EvidenceItemResponse] = Field(default_factory=list)
    recommendations: list[RecommendationResponse] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    requires_human_approval: bool = False
    model_used: str | None = None
    created_at: str


class ConversationSummaryResponse(BaseModel):
    conversation_id: str
    title: str
    dataset_id: int | None = None
    dataset_name: str | None = None
    message_count: int
    created_at: str
    updated_at: str


class ConversationListResponse(BaseModel):
    count: int
    items: list[ConversationSummaryResponse] = Field(default_factory=list)


class ConversationMessageItem(BaseModel):
    message_id: str
    role: Literal["user", "assistant"]
    content: str
    intent: str | None = None
    agents_used: list[str] = Field(default_factory=list)
    key_findings: list[str] = Field(default_factory=list)
    evidence: list[EvidenceItemResponse] = Field(default_factory=list)
    recommendations: list[RecommendationResponse] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    requires_human_approval: bool = False
    created_at: str


class ConversationDetailResponse(BaseModel):
    conversation: ConversationSummaryResponse
    messages: list[ConversationMessageItem] = Field(default_factory=list)


class ConversationDeleteResponse(BaseModel):
    success: bool
    deleted_conversation_id: str
    message: str
