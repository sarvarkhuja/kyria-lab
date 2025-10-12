from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
from datetime import datetime

from app.db.session import get_db
from app.models import User
from app.services.websocket_manager import manager
from app.services.ws_message_handlers import MessageHandlerFactory
from app.core.security import decode_token
from app.core.exceptions import AuthenticationError, ValidationError, AppException
from app.schemas.websocket import MessageType
from app.utils.logger import logger
from app.utils.helpers import build_system_message, build_error_message

router = APIRouter(prefix="/ws", tags=["websocket"])


async def authenticate_websocket(
    token: str, db: AsyncSession
) -> User:
    """
    Authenticate WebSocket connection

    Args:
        token: JWT access token
        db: Database session

    Returns:
        Authenticated User instance

    Raises:
        AuthenticationError: If authentication fails
    """
    try:
        logger.info(f"Authenticating WebSocket with token: {token[:20]}...")

        # Decode token
        payload = decode_token(token)
        user_id = payload.get("sub")

        if not user_id:
            raise AuthenticationError("No user_id found in token")

        # Get user from database
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()

        if not user:
            raise AuthenticationError(f"User not found: {user_id}")

        if not user.is_active:
            raise AuthenticationError(f"User is not active: {user_id}")

        logger.info(f"WebSocket authenticated successfully for user: {user.username}")
        return user

    except AuthenticationError:
        raise
    except Exception as e:
        logger.error(f"WebSocket authentication error: {e}")
        raise AuthenticationError(f"Authentication failed: {str(e)}")


@router.websocket("/chat")
async def websocket_chat_endpoint(
    websocket: WebSocket,
    token: str = Query(..., description="JWT access token"),
    db: AsyncSession = Depends(get_db),
):
    """
    WebSocket endpoint for real-time chat and query processing

    This endpoint handles:
    - Real-time chat with LLM
    - Natural language queries for API operations
    - Streaming responses

    Query Parameters:
        token: JWT access token for authentication

    Message Format (JSON):
        {
            "type": "chat" | "query",
            "data": {
                // Chat message
                "conversation_id": "conv_id",
                "content": "message content"

                // OR Query message
                "query": "Get latest invoices",
                "session_id": "session_id",
                "context": {}
            }
        }
    """
    # Accept connection first
    await websocket.accept()

    user: Optional[User] = None

    try:
        # Authenticate
        user = await authenticate_websocket(token, db)

        # Register connection
        manager.active_connections[user.id] = manager.active_connections.get(user.id, set())
        manager.active_connections[user.id].add(websocket)
        logger.info(f"User {user.id} connected via WebSocket")

        # Send welcome message
        await websocket.send_json(
            build_system_message("Connected to chat server", "info")
        )

        # Main message loop
        await _handle_messages(websocket, user, token, db)

    except AuthenticationError as e:
        logger.error(f"WebSocket authentication failed: {e.message}")
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)

    except WebSocketDisconnect:
        if user:
            manager.disconnect(websocket, user.id)
            logger.info(f"User {user.id} disconnected from WebSocket")

    except Exception as e:
        logger.error(f"WebSocket error: {e}", exc_info=True)
        if user:
            manager.disconnect(websocket, user.id)
        try:
            await websocket.send_json(
                build_error_message("Internal server error", "INTERNAL_ERROR")
            )
        except:
            pass


async def _handle_messages(
    websocket: WebSocket, user: User, token: str, db: AsyncSession
) -> None:
    """
    Handle incoming WebSocket messages

    Args:
        websocket: WebSocket connection
        user: Authenticated user
        token: Authentication token
        db: Database session
    """
    while True:
        try:
            # Receive message
            data = await websocket.receive_json()
            message_type = data.get("type")
            message_data = data.get("data", {})

            logger.debug(f"Received message type '{message_type}' from user {user.id}")

            # Create appropriate handler
            try:
                handler = MessageHandlerFactory.create_handler(message_type, db, user, token)
                await handler.handle(message_data)

            except ValidationError as e:
                logger.warning(f"Validation error: {e.message}")
                await websocket.send_json(
                    build_error_message(e.message, e.code)
                )

            except AppException as e:
                logger.error(f"Application error: {e.message}")
                await websocket.send_json(
                    build_error_message(e.message, e.code)
                )

            except Exception as e:
                logger.error(f"Unexpected error handling message: {e}", exc_info=True)
                await websocket.send_json(
                    build_error_message("Failed to process message", "PROCESSING_ERROR")
                )

        except WebSocketDisconnect:
            raise  # Re-raise to be handled by outer try/except
        except Exception as e:
            logger.error(f"Error in message loop: {e}", exc_info=True)
            # Continue loop unless it's a disconnect
