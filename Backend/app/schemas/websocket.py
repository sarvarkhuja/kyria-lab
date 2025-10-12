from pydantic import BaseModel, Field
from typing import Optional, Any, Dict
from enum import Enum


class MessageType(str, Enum):
    """WebSocket message types"""
    CHAT = "chat"
    QUERY = "query"
    SYSTEM = "system"
    ERROR = "error"
    STATUS = "status"


class WebSocketMessage(BaseModel):
    """Base WebSocket message schema"""
    type: MessageType
    data: Dict[str, Any]
    timestamp: Optional[str] = None


class ChatMessageRequest(BaseModel):
    """Chat message request from client"""
    conversation_id: str = Field(..., description="ID of the conversation")
    content: str = Field(..., min_length=1, description="Message content")
    role: str = Field(default="user", description="Message role")


class ChatMessageResponse(BaseModel):
    """Chat message response to client"""
    message_id: str
    conversation_id: str
    content: str
    role: str
    created_at: str


class SystemMessage(BaseModel):
    """System message"""
    message: str
    level: str = "info"  # info, warning, error


class ErrorMessage(BaseModel):
    """Error message"""
    error: str
    code: Optional[str] = None
    details: Optional[Dict[str, Any]] = None


class QueryRequest(BaseModel):
    """Natural language query request from client"""
    query: str = Field(..., min_length=1, description="Natural language query")
    session_id: Optional[str] = Field(None, description="Session ID for context")
    context: Optional[Dict[str, Any]] = Field(None, description="Additional context")


class QueryResponse(BaseModel):
    """Query response to client"""
    query: str
    intent: str
    formatted_response: str
    data: Optional[Any] = None
    metadata: Dict[str, Any] = {}
