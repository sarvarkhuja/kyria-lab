from pydantic import BaseModel, Field
from typing import Optional, Any, Dict
from enum import Enum


class MessageType(str, Enum):
    """WebSocket message types"""
    CHAT = "chat"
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
