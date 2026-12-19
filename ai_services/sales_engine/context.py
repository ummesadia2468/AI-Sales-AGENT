"""In-memory conversation context store."""

import logging
from collections import OrderedDict
from threading import RLock
from typing import cast

from ai_services.ollama.models import OllamaChatMessage


class ConversationContextStore:
    def __init__(
        self,
        max_messages: int = 16,
        supabase_client: object | None = None,
        max_conversations: int = 500,
    ) -> None:
        self.max_messages = max_messages
        self.max_conversations = max_conversations
        self.supabase_client = supabase_client
        self._contexts: OrderedDict[
            str,
            list[OllamaChatMessage],
        ] = OrderedDict()
        self._lock = RLock()

    def append(self, conversation_id: str, message: OllamaChatMessage) -> None:
        with self._lock:
            context = self._contexts.setdefault(conversation_id, [])
            context.append(message)
            if len(context) > self.max_messages:
                del context[:-self.max_messages]
            self._contexts.move_to_end(conversation_id)
            if len(self._contexts) > self.max_conversations:
                self._contexts.popitem(last=False)
        try:
            self._persist_message(conversation_id, message)
        except Exception as exc:
            logging.getLogger(__name__).warning(
                "Conversation persistence failed",
                extra={"conversation_id": conversation_id, "error": str(exc)},
            )

    def get(self, conversation_id: str) -> list[OllamaChatMessage]:
        with self._lock:
            if conversation_id not in self._contexts:
                context: list[OllamaChatMessage] = []
            else:
                context = list(self._contexts[conversation_id])
                self._contexts.move_to_end(conversation_id)
        if not context and self.supabase_client is not None:
            try:
                context = self._load_messages(conversation_id)
            except Exception as exc:
                logging.getLogger(__name__).warning(
                    "Conversation restore failed",
                    extra={
                        "conversation_id": conversation_id,
                        "error": str(exc),
                    },
                )
        if context:
            with self._lock:
                self._contexts[conversation_id] = context
                self._contexts.move_to_end(conversation_id)
                if len(self._contexts) > self.max_conversations:
                    self._contexts.popitem(last=False)
        return context

    def _persist_message(
        self,
        conversation_id: str,
        message: OllamaChatMessage,
    ) -> None:
        if self.supabase_client is None:
            return
        conversation_response = (
            self.supabase_client.table("conversations")
            .select("id")
            .eq("external_reference", conversation_id)
            .limit(1)
            .execute()
        )
        rows = cast(list[dict[str, object]], conversation_response.data)
        if rows:
            conversation_db_id = rows[0].get("id")
        else:
            insert_response = (
                self.supabase_client.table("conversations")
                .insert(
                    {
                        "external_reference": conversation_id,
                        "status": "active",
                        "channel": "widget",
                    }
                )
                .execute()
            )
            insert_rows = cast(
                list[dict[str, object]],
                insert_response.data,
            )
            conversation_db_id = (
                insert_rows[0].get("id") if insert_rows else None
            )
        if not isinstance(conversation_db_id, str):
            return
        (
            self.supabase_client.table("messages")
            .insert(
                {
                    "conversation_id": conversation_db_id,
                    "role": message.role,
                    "content": message.content,
                    "sources": [],
                }
            )
            .execute()
        )

    def _load_messages(
        self,
        conversation_id: str,
    ) -> list[OllamaChatMessage]:
        if self.supabase_client is None:
            return []
        conversation_response = (
            self.supabase_client.table("conversations")
            .select("id")
            .eq("external_reference", conversation_id)
            .limit(1)
            .execute()
        )
        rows = cast(list[dict[str, object]], conversation_response.data)
        if not rows:
            return []
        conversation_db_id = rows[0].get("id")
        if not isinstance(conversation_db_id, str):
            return []
        message_response = (
            self.supabase_client.table("messages")
            .select("role,content")
            .eq("conversation_id", conversation_db_id)
            .order("created_at")
            .limit(self.max_messages)
            .execute()
        )
        messages: list[OllamaChatMessage] = []
        for row in cast(list[dict[str, object]], message_response.data):
            role = row.get("role")
            content = row.get("content")
            if (
                isinstance(role, str)
                and role in ("system", "user", "assistant")
                and isinstance(content, str)
            ):
                messages.append(
                    OllamaChatMessage(role=role, content=content)
                )
        return messages

