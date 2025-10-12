from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
from datetime import datetime

from app.db.session import get_db
from app.models import User, Conversation, Message, RoleEnum
from app.models.conversation import VisibilityEnum
from app.services.websocket_manager import manager
from app.services.openai_service import openai_service
from app.core.security import decode_token
from app.utils.logger import logger
from app.schemas.websocket import MessageType

router = APIRouter(prefix="/ws", tags=["websocket"])


async def get_current_user_ws(
    token: str = Query(..., description="JWT access token"),
    db: AsyncSession = Depends(get_db)
) -> Optional[User]:
    """Get current user from WebSocket token"""
    try:
        logger.info(f"Attempting WebSocket authentication with token: {token[:20]}...")
        payload = decode_token(token)
        logger.info(f"Token decoded successfully. Payload: {payload}")
        
        user_id = payload.get("sub")
        if not user_id:
            logger.error("No user_id (sub) found in token payload")
            return None

        result = await db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()

        if not user:
            logger.error(f"User not found in database: {user_id}")
            return None
            
        if not user.is_active:
            logger.error(f"User is not active: {user_id}")
            return None

        logger.info(f"WebSocket authentication successful for user: {user.username}")
        return user

    except Exception as e:
        logger.error(f"WebSocket authentication error: {type(e).__name__}: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return None


@router.websocket("/chat")
async def websocket_chat_endpoint(
    websocket: WebSocket,
    token: str = Query(..., description="JWT access token"),
    db: AsyncSession = Depends(get_db)
):
    """
    WebSocket endpoint for real-time chat

    Query Parameters:
    - token: JWT access token for authentication

    Message format:
    {
        "type": "chat",
        "data": {
            "conversation_id": "conv_id",
            "content": "message content"
        }
    }
    """
    # Accept the connection first
    await websocket.accept()
    
    # Then check authentication
    user = await get_current_user_ws(token, db)

    if not user:
        logger.error("WebSocket authentication failed, closing connection")
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    # Register the connection
    manager.active_connections[user.id] = manager.active_connections.get(user.id, set())
    manager.active_connections[user.id].add(websocket)
    logger.info(f"User {user.id} connected via WebSocket")

    try:
        # Send welcome message
        await websocket.send_json({
            "type": MessageType.SYSTEM,
            "data": {
                "message": "Connected to chat server",
                "level": "info"
            },
            "timestamp": datetime.utcnow().isoformat()
        })

        while True:
            # Receive message from client
            data = await websocket.receive_json()

            message_type = data.get("type")
            message_data = data.get("data", {})

            if message_type == MessageType.CHAT:
                # Handle chat message
                conversation_id = message_data.get("conversation_id")
                content = message_data.get("content")

                if not conversation_id or not content:
                    await websocket.send_json({
                        "type": MessageType.ERROR,
                        "data": {
                            "error": "Missing conversation_id or content",
                            "code": "INVALID_REQUEST"
                        },
                        "timestamp": datetime.utcnow().isoformat()
                    })
                    continue

                # Get or create conversation
                result = await db.execute(
                    select(Conversation).where(
                        Conversation.id == conversation_id,
                        Conversation.user_id == user.id
                    )
                )
                conversation = result.scalar_one_or_none()

                # If conversation doesn't exist, create it
                if not conversation:
                    logger.info(f"Creating new conversation: {conversation_id}")
                    conversation = Conversation(
                        id=conversation_id,
                        title="New Chat",
                        user_id=user.id,
                        visibility=VisibilityEnum.PRIVATE
                    )
                    db.add(conversation)
                    await db.commit()
                    await db.refresh(conversation)
                    logger.info(f"Created conversation {conversation_id} for user {user.id}")

                # Save message to database
                new_message = Message(
                    conversation_id=conversation_id,
                    role=RoleEnum.USER,
                    content=content
                )

                db.add(new_message)
                await db.commit()
                await db.refresh(new_message)

                # Send confirmation back to user
                await manager.send_personal_message({
                    "type": MessageType.CHAT,
                    "data": {
                        "message_id": new_message.id,
                        "conversation_id": conversation_id,
                        "content": content,
                        "role": "user",
                        "created_at": new_message.created_at.isoformat()
                    },
                    "timestamp": datetime.utcnow().isoformat()
                }, user.id)

                logger.info(f"Message saved: {new_message.id} in conversation {conversation_id}")

                # Get conversation history
                history_result = await db.execute(
                    select(Message)
                    .where(Message.conversation_id == conversation_id)
                    .order_by(Message.created_at)
                )
                history_messages = history_result.scalars().all()

                # Format messages for OpenAI
                openai_messages = [
                    {"role": msg.role.value, "content": msg.content}
                    for msg in history_messages
                ]

                # Send response start notification
                await manager.send_personal_message({
                    "type": "response_start",
                    "data": {
                        "conversation_id": conversation_id
                    },
                    "timestamp": datetime.utcnow().isoformat()
                }, user.id)

                # Stream OpenAI response
                assistant_message_id = None
                full_response = ""

                try:
                    async for chunk in openai_service.stream_chat_completion(openai_messages):
                        if not assistant_message_id:
                            # Create assistant message on first chunk
                            assistant_message = Message(
                                conversation_id=conversation_id,
                                role=RoleEnum.ASSISTANT,
                                content=""
                            )
                            db.add(assistant_message)
                            await db.commit()
                            await db.refresh(assistant_message)
                            assistant_message_id = assistant_message.id

                        full_response += chunk

                        # Send chunk to client
                        await manager.send_personal_message({
                            "type": "response_chunk",
                            "data": {
                                "message_id": assistant_message_id,
                                "conversation_id": conversation_id,
                                "content": chunk
                            },
                            "timestamp": datetime.utcnow().isoformat()
                        }, user.id)

                    # Update the assistant message with full response
                    if assistant_message_id:
                        result = await db.execute(
                            select(Message).where(Message.id == assistant_message_id)
                        )
                        assistant_message = result.scalar_one()
                        assistant_message.content = full_response
                        await db.commit()

                    # Send response end notification
                    await manager.send_personal_message({
                        "type": "response_end",
                        "data": {
                            "message_id": assistant_message_id,
                            "conversation_id": conversation_id
                        },
                        "timestamp": datetime.utcnow().isoformat()
                    }, user.id)

                    logger.info(f"OpenAI response completed for conversation {conversation_id}")

                except Exception as e:
                    logger.error(f"Error streaming OpenAI response: {e}")
                    await manager.send_personal_message({
                        "type": MessageType.ERROR,
                        "data": {
                            "error": "Failed to generate response",
                            "code": "OPENAI_ERROR"
                        },
                        "timestamp": datetime.utcnow().isoformat()
                    }, user.id)

            else:
                await websocket.send_json({
                    "type": MessageType.ERROR,
                    "data": {
                        "error": f"Unknown message type: {message_type}",
                        "code": "UNKNOWN_TYPE"
                    },
                    "timestamp": datetime.utcnow().isoformat()
                })

    except WebSocketDisconnect:
        manager.disconnect(websocket, user.id)
        logger.info(f"User {user.id} disconnected from WebSocket")

    except Exception as e:
        logger.error(f"WebSocket error for user {user.id}: {e}")
        manager.disconnect(websocket, user.id)
        try:
            await websocket.send_json({
                "type": MessageType.ERROR,
                "data": {
                    "error": "Internal server error",
                    "code": "INTERNAL_ERROR"
                },
                "timestamp": datetime.utcnow().isoformat()
            })
        except:
            pass
