"""
Message repository for database operations on chat messages
"""
from typing import List, Optional
from uuid import uuid4
from datetime import datetime, timezone

from sqlalchemy import select, desc, and_
from sqlalchemy.ext.asyncio import AsyncSession

from src.repositories.base import BaseRepository
from src.models import ChatMessage


class MessageRepository(BaseRepository[ChatMessage]):
    """
    Repository for ChatMessage CRUD operations.
    
    Provides specialized methods for message management including:
    - Message creation with automatic timestamps
    - Conversation-scoped message retrieval with pagination
    - Read status tracking
    - Message search and filtering
    """

    def __init__(self, db: AsyncSession):
        """
        Initialize message repository.
        
        Args:
            db: AsyncSession for database operations
        """
        super().__init__(ChatMessage, db)

    async def create_message(
        self,
        conversation_id: str,
        sender_id: str,
        content: str,
        metadata: Optional[dict] = None,
    ) -> ChatMessage:
        """
        Create and persist a new message.
        
        Args:
            conversation_id: ID of the conversation
            sender_id: ID of the message sender
            content: Message text content
            metadata: Optional metadata (sender name, role, etc)
        
        Returns:
            Created ChatMessage object
            
        Raises:
            ValueError: If required fields are missing
        """
        if not conversation_id or not sender_id or not content:
            raise ValueError("conversation_id, sender_id, and content are required")

        message = ChatMessage(
            id=str(uuid4()),
            conversation_id=conversation_id,
            sender_id=sender_id,
            content=content,
            read_status="N",
            metadata=metadata or {},
        )

        self.db.add(message)
        await self.commit()

        return message

    async def get_messages_for_conversation(
        self,
        conversation_id: str,
        skip: int = 0,
        limit: int = 50,
        reverse: bool = True,
    ) -> List[ChatMessage]:
        """
        Get messages for a conversation with pagination.
        
        Messages are returned in reverse chronological order (newest first) by default.
        
        Args:
            conversation_id: ID of the conversation
            skip: Number of messages to skip (pagination offset)
            limit: Maximum number of messages to return
            reverse: If True, return newest first; if False, oldest first
        
        Returns:
            List of ChatMessage objects
            
        Raises:
            ValueError: If conversation_id is empty
        """
        if not conversation_id:
            raise ValueError("conversation_id is required")

        # Ensure reasonable pagination bounds
        skip = max(0, skip)
        limit = min(limit, 1000)  # Max 1000 per query

        # Build query
        query = select(ChatMessage).where(ChatMessage.conversation_id == conversation_id)

        # Order by timestamp
        if reverse:
            query = query.order_by(desc(ChatMessage.created_at))
        else:
            query = query.order_by(ChatMessage.created_at)

        # Apply pagination
        query = query.offset(skip).limit(limit)

        # Execute query
        result = await self.db.execute(query)
        return result.scalars().all()

    async def mark_as_read(self, message_id: str, user_id: str) -> ChatMessage:
        """
        Mark a message as read by a specific user.
        
        Args:
            message_id: ID of the message to mark as read
            user_id: ID of the user marking as read
        
        Returns:
            Updated ChatMessage object
            
        Raises:
            ValueError: If message not found
        """
        message = await self.get(message_id)

        if not message:
            raise ValueError(f"Message {message_id} not found")

        message.read_status = "Y"
        await self.commit()

        return message

    async def mark_conversation_as_read(
        self, conversation_id: str, user_id: str
    ) -> int:
        """
        Mark all messages in a conversation as read for a user.
        
        Args:
            conversation_id: ID of the conversation
            user_id: ID of the user
        
        Returns:
            Number of messages marked as read
        """
        # Get all unread messages in conversation
        messages = await self.list_by_filter(
            conversation_id=conversation_id,
            # Note: SQLAlchemy query for read_status='N' needs raw SQL for JSON filtering
        )

        count = 0
        for message in messages:
            if message.read_status != "Y":
                message.read_status = "Y"
                count += 1

        if count > 0:
            await self.commit()

        return count

    async def search_messages(
        self,
        conversation_id: str,
        query: str,
        skip: int = 0,
        limit: int = 50,
    ) -> List[ChatMessage]:
        """
        Search messages in a conversation by content.
        
        Args:
            conversation_id: ID of the conversation
            query: Search query string
            skip: Pagination offset
            limit: Maximum results
        
        Returns:
            List of matching ChatMessage objects
        """
        if not query:
            return []

        # Use LIKE for case-insensitive search (SQLite compatible)
        search_term = f"%{query}%"

        stmt = select(ChatMessage).where(
            and_(
                ChatMessage.conversation_id == conversation_id,
                ChatMessage.content.ilike(search_term),
            )
        )

        stmt = stmt.order_by(desc(ChatMessage.created_at)).offset(skip).limit(limit)

        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_message_count(self, conversation_id: str) -> int:
        """
        Get total message count for a conversation.
        
        Args:
            conversation_id: ID of the conversation
        
        Returns:
            Total number of messages
        """
        stmt = select(ChatMessage).where(ChatMessage.conversation_id == conversation_id)
        result = await self.db.execute(stmt)
        return len(result.scalars().all())

    async def delete_old_messages(self, days: int = 730) -> int:
        """
        Delete messages older than specified days.
        
        Args:
            days: Messages older than this many days will be deleted
        
        Returns:
            Number of messages deleted
            
        Note:
            This respects MESSAGE_RETENTION_DAYS config (default 730 = 2 years)
        """
        cutoff_date = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0) 
        cutoff_date = cutoff_date.replace(day=cutoff_date.day - days)

        stmt = select(ChatMessage).where(ChatMessage.created_at < cutoff_date)
        result = await self.db.execute(stmt)
        messages = result.scalars().all()

        count = len(messages)
        for message in messages:
            await self.delete(message.id)

        return count
