"""
Chat message model
"""

from sqlalchemy import Column, String, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship

from src.database import Base
from src.models import TimestampMixin


class ChatMessage(Base, TimestampMixin):
    """
    Individual chat message model
    
    Attributes:
        id: Unique message identifier
        conversation_id: Reference to the conversation
        sender_id: Reference to the sending user
        content: Message text content
        read_status: Whether message has been read (Y/N)
        reactions: JSON object with message reactions
        metadata: Additional message metadata (e.g., edits, mentions)
    """

    __tablename__ = "messages"

    id = Column(String(36), primary_key=True, index=True)
    conversation_id = Column(
        String(36), ForeignKey("conversations.id"), nullable=False, index=True
    )
    sender_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    content = Column(Text, nullable=False)
    read_status = Column(String(1), default="N", nullable=False)
    reactions = Column(JSON, default={}, nullable=False)
    metadata = Column(JSON, default={}, nullable=True)

    # Relationships
    conversation = relationship("ChatConversation", back_populates="messages")
    sender = relationship("User", back_populates="sent_messages", foreign_keys=[sender_id])

    def __repr__(self) -> str:
        return (
            f"<ChatMessage(id={self.id}, sender={self.sender_id}, "
            f"conversation={self.conversation_id})>"
        )

    @property
    def sender_name(self) -> str:
        """Get sender's display name"""
        if self.sender:
            return self.sender.name
        return "Unknown"

    @property
    def sender_role(self) -> str:
        """Get sender's role"""
        if self.sender:
            return self.sender.role.value
        return "unknown"

    @property
    def is_read(self) -> bool:
        """Check if message has been read"""
        return self.read_status == "Y"

    def mark_as_read(self):
        """Mark message as read"""
        self.read_status = "Y"

    def add_reaction(self, user_id: str, reaction: str):
        """
        Add a reaction to the message.
        
        Args:
            user_id: User adding the reaction
            reaction: Reaction emoji or identifier
        """
        if reaction not in self.reactions:
            self.reactions[reaction] = []
        if user_id not in self.reactions[reaction]:
            self.reactions[reaction].append(user_id)

    def remove_reaction(self, user_id: str, reaction: str):
        """
        Remove a reaction from the message.
        
        Args:
            user_id: User removing the reaction
            reaction: Reaction emoji or identifier
        """
        if reaction in self.reactions and user_id in self.reactions[reaction]:
            self.reactions[reaction].remove(user_id)
            if not self.reactions[reaction]:
                del self.reactions[reaction]
