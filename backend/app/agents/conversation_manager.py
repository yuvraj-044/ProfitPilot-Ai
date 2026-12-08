"""Persistent SQLAlchemy conversation and history management."""

import json
import re
from typing import Any
from uuid import uuid4

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.agents.safety import MAX_HISTORY_MESSAGES
from app.models.conversation import Conversation, ConversationMessage

SAFE_CONV_UID_RE = re.compile(r"^[a-f0-9]{32}$")


class ConversationNotFoundError(LookupError):
    """Raised when a requested conversation does not exist or has an invalid identifier."""


def _make_title(initial_question: str) -> str:
    cleaned = " ".join(initial_question.strip().split())
    if not cleaned:
        return "Business Intelligence Inquiry"
    return cleaned[:77] + "..." if len(cleaned) > 80 else cleaned


class ConversationManager:
    """CRUD and bounded history retrieval for isolated AI conversations."""

    def create_conversation(
        self,
        db: Session,
        *,
        initial_question: str,
        dataset_id: int | None,
        dataset_name: str | None,
    ) -> Conversation:
        conv = Conversation(
            conversation_uid=uuid4().hex,
            title=_make_title(initial_question),
            dataset_id=dataset_id,
            dataset_name_snapshot=dataset_name,
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)
        return conv

    def get_conversation(self, db: Session, conversation_id: str) -> Conversation:
        cleaned = (conversation_id or "").strip()
        if not SAFE_CONV_UID_RE.match(cleaned):
            raise ConversationNotFoundError(f"Invalid conversation_id '{conversation_id}'.")
        conv = db.scalar(
            select(Conversation).where(Conversation.conversation_uid == cleaned)
        )
        if conv is None:
            raise ConversationNotFoundError(f"Conversation '{conversation_id}' not found.")
        return conv

    def list_conversations(self, db: Session, *, limit: int = 50) -> list[Conversation]:
        bounded = max(1, min(int(limit), 100))
        return list(
            db.scalars(
                select(Conversation)
                .order_by(desc(Conversation.updated_at), desc(Conversation.id))
                .limit(bounded)
            ).all()
        )

    def delete_conversation(self, db: Session, conversation_id: str) -> str:
        conv = self.get_conversation(db, conversation_id)
        uid = conv.conversation_uid
        db.delete(conv)
        db.commit()
        return uid

    def append_message(
        self,
        db: Session,
        conversation: Conversation,
        *,
        role: str,
        content: str,
        intent: str | None = None,
        agents_used: list[str] | None = None,
        structured_payload: dict[str, Any] | None = None,
    ) -> ConversationMessage:
        msg = ConversationMessage(
            message_uid=uuid4().hex,
            conversation_id=conversation.id,
            role=role,
            content=content,
            intent=intent,
            agents_used_json=json.dumps(agents_used or []),
            structured_payload_json=(
                json.dumps(structured_payload) if structured_payload is not None else None
            ),
        )
        db.add(msg)
        # Touch conversation updated_at explicitly
        conversation.dataset_name_snapshot = conversation.dataset_name_snapshot
        db.commit()
        db.refresh(msg)
        db.refresh(conversation)
        return msg

    def get_trimmed_history(
        self,
        db: Session,
        conversation: Conversation,
        *,
        max_messages: int = MAX_HISTORY_MESSAGES,
    ) -> list[dict[str, str]]:
        """Return recent user/assistant turns safely trimmed for Groq context injection."""
        rows = list(
            db.scalars(
                select(ConversationMessage)
                .where(ConversationMessage.conversation_id == conversation.id)
                .order_by(desc(ConversationMessage.id))
                .limit(max_messages)
            ).all()
        )
        rows.reverse()
        return [
            {
                "role": row.role,
                "content": row.content[:800],
            }
            for row in rows
        ]

    @staticmethod
    def serialize_conversation_summary(conv: Conversation) -> dict[str, Any]:
        return {
            "conversation_id": conv.conversation_uid,
            "title": conv.title,
            "dataset_id": conv.dataset_id,
            "dataset_name": conv.dataset_name_snapshot,
            "message_count": len(conv.messages),
            "created_at": conv.created_at.isoformat(),
            "updated_at": conv.updated_at.isoformat(),
        }

    @staticmethod
    def serialize_message(msg: ConversationMessage) -> dict[str, Any]:
        payload = (
            json.loads(msg.structured_payload_json)
            if msg.structured_payload_json
            else {}
        )
        return {
            "message_id": msg.message_uid,
            "role": msg.role,
            "content": msg.content,
            "intent": msg.intent,
            "agents_used": json.loads(msg.agents_used_json or "[]"),
            "key_findings": payload.get("key_findings", []),
            "evidence": payload.get("evidence", []),
            "recommendations": payload.get("recommendations", []),
            "limitations": payload.get("limitations", []),
            "sources": payload.get("sources", []),
            "requires_human_approval": payload.get("requires_human_approval", False),
            "created_at": msg.created_at.isoformat(),
        }
