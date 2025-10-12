"""
Conversation Service - Handles all conversation and message database operations
Provides a clean service layer separating business logic from data access
"""
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime

from app.models import Conversation, Message, RoleEnum
from app.models.conversation import VisibilityEnum
from app.utils.logger import logger


class ConversationService:
    """Service for managing conversations and messages"""

    @staticmethod
    async def get_or_create_conversation(
        db: AsyncSession,
        conversation_id: str,
        user_id: str,
        title: str = "New Chat"
    ) -> Conversation:
        """
        Get an existing conversation or create a new one

        Args:
            db: Database session
            conversation_id: Unique conversation identifier
            user_id: User ID who owns the conversation
            title: Title for new conversations

        Returns:
            Conversation instance
        """
        # Try to get existing conversation
        result = await db.execute(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.user_id == user_id
            )
        )
        conversation = result.scalar_one_or_none()

        # Create if doesn't exist
        if not conversation:
            logger.info(f"Creating new conversation: {conversation_id} for user {user_id}")
            conversation = Conversation(
                id=conversation_id,
                title=title,
                user_id=user_id,
                visibility=VisibilityEnum.PRIVATE
            )
            db.add(conversation)
            await db.commit()
            await db.refresh(conversation)
            logger.info(f"Conversation {conversation_id} created successfully")

        return conversation

    @staticmethod
    async def save_message(
        db: AsyncSession,
        conversation_id: str,
        role: RoleEnum,
        content: str
    ) -> Message:
        """
        Save a message to the database

        Args:
            db: Database session
            conversation_id: ID of the conversation
            role: Message role (USER or ASSISTANT)
            content: Message content

        Returns:
            Created Message instance
        """
        message = Message(
            conversation_id=conversation_id,
            role=role,
            content=content
        )
        db.add(message)
        await db.commit()
        await db.refresh(message)

        logger.debug(f"Message {message.id} saved in conversation {conversation_id}")
        return message

    @staticmethod
    async def get_conversation_history(
        db: AsyncSession,
        conversation_id: str,
        limit: Optional[int] = None
    ) -> List[Message]:
        """
        Get conversation message history

        Args:
            db: Database session
            conversation_id: ID of the conversation
            limit: Optional limit on number of messages to retrieve

        Returns:
            List of Message instances ordered by creation time
        """
        query = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at)
        )

        if limit:
            query = query.limit(limit)

        result = await db.execute(query)
        return list(result.scalars().all())

    @staticmethod
    async def update_message_content(
        db: AsyncSession,
        message_id: int,
        content: str
    ) -> Optional[Message]:
        """
        Update the content of an existing message

        Args:
            db: Database session
            message_id: ID of the message to update
            content: New content

        Returns:
            Updated Message instance or None if not found
        """
        result = await db.execute(
            select(Message).where(Message.id == message_id)
        )
        message = result.scalar_one_or_none()

        if message:
            message.content = content
            await db.commit()
            await db.refresh(message)
            logger.debug(f"Message {message_id} content updated")

        return message

    @staticmethod
    def format_history_for_llm(messages: List[Message]) -> List[dict]:
        """
        Format conversation history for LLM consumption

        Args:
            messages: List of Message instances

        Returns:
            List of dictionaries with role and content keys
        """
        return [
            {"role": msg.role.value, "content": msg.content}
            for msg in messages
        ]


# Global service instance
conversation_service = ConversationService()
