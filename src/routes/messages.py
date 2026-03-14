"""
REST API endpoints for message operations
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db_session
from src.middleware.auth import get_auth_context
from src.auth import AuthContext
from src.repositories.message_repository import MessageRepository
from src.models import ChatConversation, Appointment, User
from src.models.schemas import MessageCreate, MessageResponse, MessageListResponse
from src.errors import ForbiddenError, NotFoundError
from src.utils.datetime import format_smart_time, get_timestamp_with_relative

router = APIRouter(prefix="/api/conversations", tags=["messages"])


async def verify_conversation_participant(
    conversation_id: str,
    user_id: str,
    db: AsyncSession,
) -> ChatConversation:
    """
    Verify that user is a participant in the conversation.
    
    Args:
        conversation_id: ID of the conversation
        user_id: ID of the user
        db: Database session
    
    Returns:
        ChatConversation object
        
    Raises:
        NotFoundError: If conversation not found
        ForbiddenError: If user is not a participant
    """
    # Get conversation with participants
    conversation = await db.get(ChatConversation, conversation_id)

    if not conversation:
        raise NotFoundError(f"Conversation {conversation_id} not found")

    # Verify user is participant
    participant_ids = [p.id for p in conversation.participants]
    if user_id not in participant_ids:
        raise ForbiddenError("You are not a participant in this conversation")

    return conversation


@router.post("/{conversation_id}/messages", response_model=MessageResponse)
async def create_message(
    conversation_id: str,
    message_in: MessageCreate,
    db: AsyncSession = Depends(get_db_session),
    auth: AuthContext = Depends(get_auth_context),
):
    """
    Create a new message in a conversation.
    
    **Authentication**: Required (X-User-ID header)
    **Authorization**: User must be conversation participant
    
    Args:
        conversation_id: ID of the conversation
        message_in: Message creation data
        db: Database session
        auth: Current user's auth context
    
    Returns:
        Created message
        
    Raises:
        NotFoundError: If conversation not found
        ForbiddenError: If user is not authorized
        ValidationError: If message data is invalid
    """
    # Verify user is participant
    await verify_conversation_participant(conversation_id, auth.user_id, db)

    # Create message repository and add message
    message_repo = MessageRepository(db)

    message = await message_repo.create_message(
        conversation_id=conversation_id,
        sender_id=auth.user_id,
        content=message_in.content,
        metadata={
            "sender_name": auth.email.split("@")[0],  # Simple display name from email
            "sender_role": auth.role,
        },
    )

    # Refresh to get relationships
    await db.refresh(message)

    # Build response with computed properties
    return MessageResponse(
        **message.__dict__,
        sender_name=message.sender_name,
        sender_role=message.sender_role,
        is_read=message.is_read,
    )


@router.get("/{conversation_id}/messages", response_model=MessageListResponse)
async def get_messages(
    conversation_id: str,
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(50, ge=1, le=1000, description="Messages per page"),
    db: AsyncSession = Depends(get_db_session),
    auth: AuthContext = Depends(get_auth_context),
):
    """
    Retrieve messages for a conversation with pagination.
    
    Messages are returned in reverse chronological order (newest first).
    
    **Authentication**: Required (X-User-ID header)
    **Authorization**: User must be conversation participant
    
    Args:
        conversation_id: ID of the conversation
        skip: Number of messages to skip
        limit: Maximum messages to return
        db: Database session
        auth: Current user's auth context
    
    Returns:
        Paginated message list
        
    Raises:
        NotFoundError: If conversation not found
        ForbiddenError: If user is not authorized
    """
    # Verify user is participant
    conversation = await verify_conversation_participant(
        conversation_id, auth.user_id, db
    )

    # Get messages
    message_repo = MessageRepository(db)
    messages = await message_repo.get_messages_for_conversation(
        conversation_id=conversation_id,
        skip=skip,
        limit=limit,
        reverse=True,
    )

    # Get total count
    total = await message_repo.get_message_count(conversation_id)

    # Build response
    message_responses = [
        MessageResponse(
            **msg.__dict__,
            sender_name=msg.sender_name,
            sender_role=msg.sender_role,
            is_read=msg.is_read,
        )
        for msg in messages
    ]

    return MessageListResponse(
        messages=message_responses,
        total=total,
        skip=skip,
        limit=limit,
        has_more=(skip + limit) < total,
    )


@router.get("/{conversation_id}/messages/{message_id}", response_model=MessageResponse)
async def get_message(
    conversation_id: str,
    message_id: str,
    db: AsyncSession = Depends(get_db_session),
    auth: AuthContext = Depends(get_auth_context),
):
    """
    Retrieve a specific message.
    
    **Authentication**: Required
    **Authorization**: User must be conversation participant
    
    Args:
        conversation_id: ID of the conversation
        message_id: ID of the message
        db: Database session
        auth: Current user's auth context
    
    Returns:
        Message object
        
    Raises:
        NotFoundError: If conversation or message not found
        ForbiddenError: If user is not authorized
    """
    # Verify conversation access
    await verify_conversation_participant(conversation_id, auth.user_id, db)

    # Get message
    message_repo = MessageRepository(db)
    message = await message_repo.get(message_id)

    if not message:
        raise NotFoundError(f"Message {message_id} not found")

    if message.conversation_id != conversation_id:
        raise NotFoundError("Message not found in this conversation")

    return MessageResponse(
        **message.__dict__,
        sender_name=message.sender_name,
        sender_role=message.sender_role,
        is_read=message.is_read,
    )


@router.post("/{conversation_id}/messages/{message_id}/mark-read")
async def mark_message_read(
    conversation_id: str,
    message_id: str,
    db: AsyncSession = Depends(get_db_session),
    auth: AuthContext = Depends(get_auth_context),
):
    """
    Mark a message as read.
    
    **Authentication**: Required
    **Authorization**: User must be conversation participant
    
    Args:
        conversation_id: ID of the conversation
        message_id: ID of the message
        db: Database session
        auth: Current user's auth context
    
    Returns:
        Updated message
        
    Raises:
        NotFoundError: If message not found
        ForbiddenError: If user is not authorized
    """
    # Verify conversation access
    await verify_conversation_participant(conversation_id, auth.user_id, db)

    # Mark as read
    message_repo = MessageRepository(db)
    message = await message_repo.mark_as_read(message_id, auth.user_id)

    if not message:
        raise NotFoundError(f"Message {message_id} not found")

    return MessageResponse(
        **message.__dict__,
        sender_name=message.sender_name,
        sender_role=message.sender_role,
        is_read=message.is_read,
    )


@router.get("/{conversation_id}/messages/search")
async def search_messages(
    conversation_id: str,
    q: str = Query(..., description="Search query"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=1000),
    db: AsyncSession = Depends(get_db_session),
    auth: AuthContext = Depends(get_auth_context),
):
    """
    Search messages in a conversation.
    
    **Authentication**: Required
    **Authorization**: User must be conversation participant
    
    Args:
        conversation_id: ID of the conversation
        q: Search query
        skip: Pagination offset
        limit: Results per page
        db: Database session
        auth: Current user's auth context
    
    Returns:
        Matching messages
        
    Raises:
        ForbiddenError: If user is not authorized
    """
    # Verify conversation access
    await verify_conversation_participant(conversation_id, auth.user_id, db)

    # Search messages
    message_repo = MessageRepository(db)
    messages = await message_repo.search_messages(
        conversation_id=conversation_id,
        query=q,
        skip=skip,
        limit=limit,
    )

    # Build response
    message_responses = [
        MessageResponse(
            **msg.__dict__,
            sender_name=msg.sender_name,
            sender_role=msg.sender_role,
            is_read=msg.is_read,
        )
        for msg in messages
    ]

    return {"messages": message_responses, "count": len(message_responses)}
