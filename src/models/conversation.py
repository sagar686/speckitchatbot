"""
Chat conversation model
"""

from sqlalchemy import Column, String, ForeignKey, Table
from sqlalchemy.orm import relationship

from src.database import Base
from src.models import TimestampMixin


# Association table for conversation participants (many-to-many)
conversation_participants = Table(
    "conversation_participants",
    Base.metadata,
    Column("conversation_id", String(36), ForeignKey("conversations.id"), primary_key=True),
    Column("user_id", String(36), ForeignKey("users.id"), primary_key=True),
)


class ChatConversation(Base, TimestampMixin):
    """
    Chat conversation container for an appointment
    
    Attributes:
        id: Unique conversation identifier
        appointment_id: Reference to the associated appointment
        participants: List of users participating in the conversation
        messages: List of messages in the conversation
    """

    __tablename__ = "conversations"

    id = Column(String(36), primary_key=True, index=True)
    appointment_id = Column(
        String(36), ForeignKey("appointments.id"), nullable=False, unique=True, index=True
    )

    # Relationships
    appointment = relationship("Appointment", back_populates="conversation")
    participants = relationship(
        "User",
        secondary=conversation_participants,
        back_populates="conversations",
    )
    messages = relationship(
        "ChatMessage",
        back_populates="conversation",
        cascade="all, delete-orphan",
        lazy="select",
    )

    def __repr__(self) -> str:
        return f"<ChatConversation(id={self.id}, appointment={self.appointment_id})>"

    def is_participant(self, user_id: str) -> bool:
        """
        Check if a user is a participant in this conversation.
        
        Args:
            user_id: User ID to check
            
        Returns:
            bool: True if user is a participant
        """
        return any(user.id == user_id for user in self.participants)

    def get_other_participants(self, user_id: str) -> list:
        """
        Get all participants except the given user.
        
        Args:
            user_id: User ID to exclude
            
        Returns:
            list: List of other participants
        """
        return [user for user in self.participants if user.id != user_id]
