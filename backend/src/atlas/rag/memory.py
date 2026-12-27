from collections import OrderedDict, deque
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

MAX_CONVERSATIONS = 256
MAX_MESSAGES_PER_CONVERSATION = 12


class ConversationTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=12000)


class ConversationMemory:
    def __init__(
        self,
        max_conversations: int = MAX_CONVERSATIONS,
        max_messages_per_conversation: int = MAX_MESSAGES_PER_CONVERSATION,
    ) -> None:
        self._max_conversations = max_conversations
        self._max_messages_per_conversation = max_messages_per_conversation
        self._conversations: OrderedDict[UUID, deque[ConversationTurn]] = OrderedDict()

    def history(self, conversation_id: UUID) -> list[ConversationTurn]:
        turns = self._conversations.get(conversation_id)
        if turns is None:
            return []

        self._conversations.move_to_end(conversation_id)
        return list(turns)

    def remember(
        self,
        conversation_id: UUID,
        question: str,
        answer: str,
    ) -> None:
        turns = self._conversations.setdefault(
            conversation_id,
            deque(maxlen=self._max_messages_per_conversation),
        )
        turns.extend(
            (
                ConversationTurn(role="user", content=question),
                ConversationTurn(role="assistant", content=answer),
            )
        )
        self._conversations.move_to_end(conversation_id)

        while len(self._conversations) > self._max_conversations:
            self._conversations.popitem(last=False)
