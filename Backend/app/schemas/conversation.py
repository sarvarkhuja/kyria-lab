from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List
from app.models.conversation import VisibilityEnum


class ConversationBase(BaseModel):
    """Base conversation schema"""
    title: str = Field(..., min_length=1, max_length=200)
    visibility: VisibilityEnum = VisibilityEnum.PRIVATE


class ConversationCreate(ConversationBase):
    """Schema for creating a conversation"""
    pass


class ConversationUpdate(BaseModel):
    """Schema for updating a conversation"""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    visibility: Optional[VisibilityEnum] = None


class ConversationResponse(ConversationBase):
    """Schema for conversation response"""
    id: str
    user_id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ConversationListResponse(BaseModel):
    """Schema for list of conversations"""
    conversations: List[ConversationResponse]
    total: int
    has_more: bool
