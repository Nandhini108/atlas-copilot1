from uuid import UUID

from atlas.rag.memory import ConversationMemory


def test_memory_keeps_a_bounded_recent_history() -> None:
    memory = ConversationMemory(max_messages_per_conversation=3)
    conversation_id = UUID("bdb940cf-cb32-4454-b4b2-ed51d56f7062")

    memory.remember(conversation_id, "Question one", "Answer one")
    memory.remember(conversation_id, "Question two", "Answer two")

    history = memory.history(conversation_id)
    assert [turn.content for turn in history] == [
        "Answer one",
        "Question two",
        "Answer two",
    ]


def test_memory_evicts_least_recently_used_conversations() -> None:
    memory = ConversationMemory(max_conversations=2)
    first = UUID("bdb940cf-cb32-4454-b4b2-ed51d56f7062")
    second = UUID("89df9dcc-3009-4cec-a969-8f72f23dd3bb")
    third = UUID("f0c1bbf0-b99b-4b2c-a313-6b9940c5dba3")

    memory.remember(first, "First question", "First answer")
    memory.remember(second, "Second question", "Second answer")
    memory.history(first)
    memory.remember(third, "Third question", "Third answer")

    assert memory.history(second) == []
    assert len(memory.history(first)) == 2
    assert len(memory.history(third)) == 2
