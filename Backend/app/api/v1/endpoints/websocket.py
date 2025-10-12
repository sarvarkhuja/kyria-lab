from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
from datetime import datetime

from app.db.session import get_db
from app.models import User, Conversation, Message, RoleEnum
from app.models.conversation import VisibilityEnum
from app.services.websocket_manager import manager
from app.services.llm_service import llm_service
from app.core.security import decode_token
from app.utils.logger import logger
from app.schemas.websocket import MessageType, QueryRequest
from app.services.query_orchestrator import query_orchestrator
import re

router = APIRouter(prefix="/ws", tags=["websocket"])


def is_query_message(content: str) -> bool:
    """
    Detect if a message is a natural language query for the API
    Returns True if the message looks like it's asking for data or actions
    """
    content_lower = content.lower().strip()
    
    # Query indicators - commands and action verbs
    query_patterns = [
        r'\b(get|show|list|find|fetch|retrieve|display|search)\b',  # Retrieval verbs
        r'\b(create|add|new|make|generate)\b',                      # Creation verbs
        r'\b(update|change|modify|edit|mark)\b',                    # Update verbs
        r'\b(delete|remove|cancel)\b',                              # Deletion verbs
        r'\b(invoice|invoices|client|clients|payment)\b',           # Domain entities
        r'^\s*(what|how|when|where|which)\b',                       # Question words
    ]
    
    # Check if message matches query patterns
    for pattern in query_patterns:
        if re.search(pattern, content_lower):
            return True
    
    return False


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

                # Get or create conversation first (needed for both query and chat)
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

                # Save user message to database first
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

                # Check if this is a query message
                if is_query_message(content):
                    logger.info(f"Detected query message: {content}")
                    
                    try:
                        # Send processing notification
                        await manager.send_personal_message({
                            "type": "query_processing",
                            "data": {
                                "query": content,
                                "conversation_id": conversation_id
                            },
                            "timestamp": datetime.utcnow().isoformat()
                        }, user.id)

                        # Process the query through orchestrator
                        result = await query_orchestrator.process_query(
                            query=content,
                            context={"conversation_id": conversation_id},
                            auth_token=token
                        )

                        # Save assistant response to database
                        assistant_message = Message(
                            conversation_id=conversation_id,
                            role=RoleEnum.ASSISTANT,
                            content=result.formatted_response
                        )
                        db.add(assistant_message)
                        await db.commit()
                        await db.refresh(assistant_message)

                        # Send the query result back
                        await manager.send_personal_message({
                            "type": MessageType.QUERY,
                            "data": {
                                "query": result.query,
                                "intent": result.classification.intent,
                                "formatted_response": result.formatted_response,
                                "data": result.execution.data if result.execution else None,
                                "metadata": result.metadata,
                                "processing_time_ms": result.processing_time_ms
                            },
                            "timestamp": datetime.utcnow().isoformat()
                        }, user.id)

                        logger.info(f"Query processed successfully: {content}")
                        continue  # Skip normal LLM chat processing

                    except Exception as e:
                        logger.error(f"Error processing query: {e}")
                        # Fall back to normal chat processing
                        logger.info("Falling back to normal chat processing")

                # Get conversation history (conversation and message already saved above)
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

                # Stream LLM response
                assistant_message_id = None
                full_response = ""

                try:
                    async for chunk in llm_service.stream_chat_completion(openai_messages):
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

                    logger.info(f"LLM response completed for conversation {conversation_id}")

                except Exception as e:
                    logger.error(f"Error streaming LLM response: {e}")
                    await manager.send_personal_message({
                        "type": MessageType.ERROR,
                        "data": {
                            "error": "Failed to generate response",
                            "code": "LLM_ERROR"
                        },
                        "timestamp": datetime.utcnow().isoformat()
                    }, user.id)

            elif message_type == MessageType.QUERY:
                # Handle natural language query
                query_text = message_data.get("query")
                session_id = message_data.get("session_id")
                query_context = message_data.get("context", {})

                if not query_text:
                    await websocket.send_json({
                        "type": MessageType.ERROR,
                        "data": {
                            "error": "Missing query text",
                            "code": "INVALID_REQUEST"
                        },
                        "timestamp": datetime.utcnow().isoformat()
                    })
                    continue

                try:
                    # Send processing notification
                    await manager.send_personal_message({
                        "type": "query_processing",
                        "data": {
                            "query": query_text,
                            "session_id": session_id
                        },
                        "timestamp": datetime.utcnow().isoformat()
                    }, user.id)

                    # Process the query through orchestrator
                    # Get the auth token from the connection
                    result = await query_orchestrator.process_query(
                        query=query_text,
                        context=query_context,
                        auth_token=token
                    )

                    # Send the result back
                    await manager.send_personal_message({
                        "type": MessageType.QUERY,
                        "data": {
                            "query": result.query,
                            "intent": result.classification.intent,
                            "formatted_response": result.formatted_response,
                            "data": result.execution.data if result.execution else None,
                            "metadata": result.metadata,
                            "processing_time_ms": result.processing_time_ms
                        },
                        "timestamp": datetime.utcnow().isoformat()
                    }, user.id)

                    logger.info(f"Query processed successfully: {query_text}")

                except Exception as e:
                    logger.error(f"Error processing query: {e}")
                    await manager.send_personal_message({
                        "type": MessageType.ERROR,
                        "data": {
                            "error": f"Failed to process query: {str(e)}",
                            "code": "QUERY_ERROR"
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
