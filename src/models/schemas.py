"""
Pydantic schemas for message validation and API responses
"""
from typing import Optional, Dict, Any, List
from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class MessageCreate(BaseModel):
    """Schema for creating a new message"""

    content: str = Field(
        ..., 
        min_length=1, 
        max_length=5000,
        description="Message content (required, max 5000 chars)"
    )

    @field_validator("content")
    @classmethod
    def validate_content(cls, v: str) -> str:
        """Validate message content"""
        if not v or not v.strip():
            raise ValueError("Message content cannot be empty")
        if len(v) > 5000:
            raise ValueError("Message content cannot exceed 5000 characters")
        return v.strip()


class MessageUpdate(BaseModel):
    """Schema for updating message (read status, reactions)"""

    read_status: Optional[str] = Field(None, description="Read status (Y/N)")
    reactions: Optional[Dict[str, List[str]]] = Field(None, description="Message reactions")


class MessageResponse(BaseModel):
    """Schema for message API response"""

    id: str
    conversation_id: str
    sender_id: str
    content: str
    read_status: str = Field(description="Y or N")
    reactions: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime

    # Computed properties
    sender_name: str = Field(description="Name of the message sender")
    sender_role: str = Field(description="Role of the message sender")
    is_read: bool = Field(description="Whether message has been read")

    class Config:
        from_attributes = True


class MessageListResponse(BaseModel):
    """Schema for paginated message list response"""

    messages: List[MessageResponse]
    total: int = Field(description="Total number of messages in conversation")
    skip: int = Field(description="Pagination offset")
    limit: int = Field(description="Messages per page")
    has_more: bool = Field(description="Whether more messages are available")


class WebSocketMessage(BaseModel):
    """Schema for WebSocket message payload"""

    type: str = Field(..., description="Message type (e.g., 'message', 'reaction', 'typing')")
    content: str = Field(..., description="Message content")
    sender_id: str = Field(..., description="Sender's user ID")
    conversation_id: str = Field(..., description="Conversation ID")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")

    @field_validator("content")
    @classmethod
    def validate_content(cls, v: str) -> str:
        """Validate message content"""
        if not v or not v.strip():
            raise ValueError("Message content cannot be empty")
        if len(v) > 5000:
            raise ValueError("Message content cannot exceed 5000 characters")
        return v.strip()


class WebSocketResponse(BaseModel):
    """Schema for WebSocket response payload"""

    type: str = Field(..., description="Response type")
    data: Dict[str, Any] = Field(..., description="Response data")
    error: Optional[str] = Field(None, description="Error message if applicable")
    timestamp: datetime = Field(default_factory=datetime.now)
