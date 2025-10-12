from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func
from typing import Optional

from app.db.session import get_db
from app.models import User, Conversation
from app.schemas.conversation import (
    ConversationCreate,
    ConversationUpdate,
    ConversationResponse,
    ConversationListResponse
)
from app.api.deps import get_current_user
from app.utils.logger import logger

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.get("", response_model=ConversationListResponse)
async def list_conversations(
    limit: int = Query(20, ge=1, le=100),
    ending_before: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List conversations for the current user with pagination

    - **limit**: Number of conversations to return (1-100)
    - **ending_before**: ID of the conversation to use as a cursor for pagination
    """
    try:
        # Base query
        query = select(Conversation).where(Conversation.user_id == current_user.id)

        # Apply cursor pagination if provided
        if ending_before:
            result = await db.execute(
                select(Conversation).where(Conversation.id == ending_before)
            )
            cursor_conversation = result.scalar_one_or_none()

            if cursor_conversation:
                query = query.where(
                    Conversation.created_at < cursor_conversation.created_at
                )

        # Order by created_at descending and limit
        query = query.order_by(desc(Conversation.created_at)).limit(limit + 1)

        result = await db.execute(query)
        conversations = list(result.scalars().all())

        # Check if there are more results
        has_more = len(conversations) > limit
        if has_more:
            conversations = conversations[:limit]

        # Get total count
        count_query = select(func.count(Conversation.id)).where(
            Conversation.user_id == current_user.id
        )
        total_result = await db.execute(count_query)
        total = total_result.scalar()

        return ConversationListResponse(
            conversations=conversations,
            total=total,
            has_more=has_more
        )

    except Exception as e:
        logger.error(f"Error listing conversations: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve conversations"
        )


@router.get("/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get a specific conversation by ID
    """
    try:
        result = await db.execute(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.user_id == current_user.id
            )
        )
        conversation = result.scalar_one_or_none()

        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )

        return conversation

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting conversation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve conversation"
        )


@router.post("", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    conversation_data: ConversationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new conversation
    """
    try:
        new_conversation = Conversation(
            title=conversation_data.title,
            visibility=conversation_data.visibility,
            user_id=current_user.id
        )

        db.add(new_conversation)
        await db.commit()
        await db.refresh(new_conversation)

        logger.info(f"Created conversation {new_conversation.id} for user {current_user.id}")

        return new_conversation

    except Exception as e:
        await db.rollback()
        logger.error(f"Error creating conversation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create conversation"
        )


@router.patch("/{conversation_id}", response_model=ConversationResponse)
async def update_conversation(
    conversation_id: str,
    conversation_data: ConversationUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update a conversation
    """
    try:
        result = await db.execute(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.user_id == current_user.id
            )
        )
        conversation = result.scalar_one_or_none()

        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )

        # Update fields
        if conversation_data.title is not None:
            conversation.title = conversation_data.title
        if conversation_data.visibility is not None:
            conversation.visibility = conversation_data.visibility

        await db.commit()
        await db.refresh(conversation)

        logger.info(f"Updated conversation {conversation_id}")

        return conversation

    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"Error updating conversation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update conversation"
        )


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete a conversation
    """
    try:
        result = await db.execute(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.user_id == current_user.id
            )
        )
        conversation = result.scalar_one_or_none()

        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )

        await db.delete(conversation)
        await db.commit()

        logger.info(f"Deleted conversation {conversation_id}")

        return None

    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"Error deleting conversation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete conversation"
        )
