from collections import defaultdict
from datetime import datetime, timezone

from xiaosu_api.chat_schemas import ChatMessage, Citation


class ChatMemory:
    def __init__(self) -> None:
        self._messages: dict[tuple[str, str], list[ChatMessage]] = defaultdict(list)

    def add_user_message(self, user_id: str, conversation_id: str, content: str) -> None:
        self._append(user_id, conversation_id, role="user", content=content)

    def add_assistant_message(
        self,
        user_id: str,
        conversation_id: str,
        content: str,
        citations: list[Citation],
    ) -> None:
        self._append(
            user_id,
            conversation_id,
            role="assistant",
            content=content,
            citations=citations,
        )

    def get_history(self, user_id: str, conversation_id: str, limit: int = 8) -> list[ChatMessage]:
        return self._messages[(user_id, conversation_id)][-limit:]

    def list_conversations(self) -> list[dict]:
        conversations: list[dict] = []
        for (user_id, conversation_id), messages in self._messages.items():
            conversations.append(
                {
                    "user_id": user_id,
                    "conversation_id": conversation_id,
                    "messages": [message.model_dump(mode="json") for message in messages],
                    "message_count": len(messages),
                }
            )
        return conversations

    def reset(self) -> None:
        self._messages.clear()

    def _append(
        self,
        user_id: str,
        conversation_id: str,
        role: str,
        content: str,
        citations: list[Citation] | None = None,
    ) -> None:
        self._messages[(user_id, conversation_id)].append(
            ChatMessage(
                role=role,  # type: ignore[arg-type]
                content=content,
                created_at=datetime.now(timezone.utc),
                citations=citations or [],
            )
        )


chat_memory = ChatMemory()
