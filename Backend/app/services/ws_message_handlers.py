"""
WebSocket Message Handlers - Separate handlers for each message type
Follows Single Responsibility Principle and makes testing easier
"""
from typing import Dict, Any
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User, RoleEnum
from app.schemas.websocket import MessageType
from app.services.websocket_manager import manager
from app.services.conversation_service import conversation_service
from app.services.query_orchestrator import query_orchestrator
from app.services.query_detector import query_detector
from app.services.llm_service import llm_service
from app.utils.logger import logger
from app.utils.helpers import build_websocket_message, build_error_message, build_system_message
from app.core.exceptions import ValidationError, QueryProcessingError, LLMError


class BaseMessageHandler:
    """Base class for message handlers"""

    def __init__(self, db: AsyncSession, user: User, token: str):
        self.db = db
        self.user = user
        self.token = token

    async def send_error(self, error_message: str, error_code: str = "ERROR"):
        """Send an error message to the user"""
        await manager.send_personal_message(
            build_error_message(error_message, error_code),
            self.user.id,
        )

    async def send_system_message(self, message: str, level: str = "info"):
        """Send a system message to the user"""
        await manager.send_personal_message(
            build_system_message(message, level),
            self.user.id,
        )


class ChatMessageHandler(BaseMessageHandler):
    """Handles chat messages with intelligent routing to query or LLM"""

    async def handle(self, message_data: Dict[str, Any]) -> None:
        """
        Handle a chat message

        Args:
            message_data: Dictionary containing conversation_id and content
        """
        conversation_id = message_data.get("conversation_id")
        content = message_data.get("content")

        # Validate input
        if not conversation_id or not content:
            raise ValidationError("Missing conversation_id or content")

        logger.info(
            f"Processing chat message in conversation {conversation_id} for user {self.user.id}"
        )

        # Get or create conversation
        conversation = await conversation_service.get_or_create_conversation(
            self.db, conversation_id, self.user.id
        )

        # Save user message
        user_message = await conversation_service.save_message(
            self.db, conversation_id, RoleEnum.USER, content
        )

        # Send confirmation
        await manager.send_personal_message(
            build_websocket_message(
                MessageType.CHAT,
                {
                    "message_id": user_message.id,
                    "conversation_id": conversation_id,
                    "content": content,
                    "role": "user",
                    "created_at": user_message.created_at.isoformat(),
                }
            ),
            self.user.id,
        )

        # Check if this is a query
        if query_detector.is_query(content):
            logger.info(f"Detected query message: {content}")
            try:
                await self._handle_query(conversation_id, content)
                return  # Skip LLM chat processing
            except Exception as e:
                logger.error(f"Query processing failed, falling back to chat: {e}")
                # Continue with normal chat processing

        # Handle as normal chat
        await self._handle_chat(conversation_id)

    async def _handle_query(self, conversation_id: str, content: str) -> None:
        """Handle message as a query"""
        # Send processing notification
        await manager.send_personal_message(
            build_websocket_message(
                "query_processing",
                {"query": content, "conversation_id": conversation_id}
            ),
            self.user.id,
        )

        # Process query
        result = await query_orchestrator.process_query(
            query=content,
            context={"conversation_id": conversation_id},
            auth_token=self.token,
        )

        # Save assistant response
        await conversation_service.save_message(
            self.db, conversation_id, RoleEnum.ASSISTANT, result.formatted_response
        )

        # Send result
        await manager.send_personal_message(
            build_websocket_message(
                MessageType.QUERY,
                {
                    "query": result.query,
                    "intent": result.classification.intent,
                    "formatted_response": result.formatted_response,
                    "data": result.execution.data if result.execution else None,
                    "metadata": result.metadata,
                    "processing_time_ms": result.processing_time_ms,
                }
            ),
            self.user.id,
        )

        logger.info(f"Query processed successfully: {content}")

    async def _handle_chat(self, conversation_id: str) -> None:
        """Handle message as normal chat with LLM"""
        # Get conversation history
        messages = await conversation_service.get_conversation_history(self.db, conversation_id)

        # Format for LLM
        llm_messages = conversation_service.format_history_for_llm(messages)

        # Send response start notification
        await manager.send_personal_message(
            build_websocket_message(
                "response_start",
                {"conversation_id": conversation_id}
            ),
            self.user.id,
        )

        # Stream LLM response
        assistant_message_id = None
        full_response = ""

        try:
            async for chunk in llm_service.stream_chat_completion(llm_messages):
                if not assistant_message_id:
                    # Create assistant message on first chunk
                    assistant_message = await conversation_service.save_message(
                        self.db, conversation_id, RoleEnum.ASSISTANT, ""
                    )
                    assistant_message_id = assistant_message.id

                full_response += chunk

                # Send chunk to client
                await manager.send_personal_message(
                    build_websocket_message(
                        "response_chunk",
                        {
                            "message_id": assistant_message_id,
                            "conversation_id": conversation_id,
                            "content": chunk,
                        }
                    ),
                    self.user.id,
                )

            # Update the assistant message with full response
            if assistant_message_id:
                await conversation_service.update_message_content(
                    self.db, assistant_message_id, full_response
                )

            # Send response end notification
            await manager.send_personal_message(
                build_websocket_message(
                    "response_end",
                    {
                        "message_id": assistant_message_id,
                        "conversation_id": conversation_id,
                    }
                ),
                self.user.id,
            )

            logger.info(f"LLM response completed for conversation {conversation_id}")

        except Exception as e:
            logger.error(f"Error streaming LLM response: {e}")
            raise LLMError(f"Failed to generate response: {str(e)}")


class QueryMessageHandler(BaseMessageHandler):
    """Handles explicit query messages (type: query)"""

    async def handle(self, message_data: Dict[str, Any]) -> None:
        """
        Handle a query message

        Args:
            message_data: Dictionary containing query text and optional context
        """
        query_text = message_data.get("query")
        session_id = message_data.get("session_id")
        query_context = message_data.get("context", {})

        # Validate input
        if not query_text:
            raise ValidationError("Missing query text")

        logger.info(f"Processing explicit query for user {self.user.id}: {query_text}")

        # Send processing notification
        await manager.send_personal_message(
            build_websocket_message(
                "query_processing",
                {"query": query_text, "session_id": session_id}
            ),
            self.user.id,
        )

        # Process the query
        result = await query_orchestrator.process_query(
            query=query_text, context=query_context, auth_token=self.token
        )

        # Send the result
        await manager.send_personal_message(
            build_websocket_message(
                MessageType.QUERY,
                {
                    "query": result.query,
                    "intent": result.classification.intent,
                    "formatted_response": result.formatted_response,
                    "data": result.execution.data if result.execution else None,
                    "metadata": result.metadata,
                    "processing_time_ms": result.processing_time_ms,
                }
            ),
            self.user.id,
        )

        logger.info(f"Explicit query processed successfully: {query_text}")


class MessageHandlerFactory:
    """Factory for creating appropriate message handlers"""

    @staticmethod
    def create_handler(
        message_type: str, db: AsyncSession, user: User, token: str
    ) -> BaseMessageHandler:
        """
        Create the appropriate handler for a message type

        Args:
            message_type: Type of message (chat, query, etc.)
            db: Database session
            user: User who sent the message
            token: Authentication token

        Returns:
            Appropriate message handler instance

        Raises:
            ValidationError: If message type is unknown
        """
        handlers = {
            MessageType.CHAT: ChatMessageHandler,
            MessageType.QUERY: QueryMessageHandler,
        }

        handler_class = handlers.get(message_type)
        if not handler_class:
            raise ValidationError(f"Unknown message type: {message_type}")

        return handler_class(db, user, token)
