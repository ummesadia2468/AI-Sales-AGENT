"""Conversation orchestration service boundary."""

from ai_services.sales_engine.engine import SalesConversationEngine


def get_conversation_engine() -> SalesConversationEngine:
    return SalesConversationEngine()

