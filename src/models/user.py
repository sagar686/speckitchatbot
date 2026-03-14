"""
User model for authentication and identification
"""

from enum import Enum
from sqlalchemy import Column, String, Enum as SQLEnum
from sqlalchemy.orm import relationship

from src.database import Base
from src.models import TimestampMixin


class UserRole(str, Enum):
    """User role enumeration"""

    PATIENT = "patient"
    STAFF = "staff"
    ADMIN = "admin"


class User(Base, TimestampMixin):
    """
    User account model for patients and staff
    
    Attributes:
        id: Unique user identifier
        email: User email address
        name: User display name
        role: User role (patient, staff, admin)
        phone: Optional phone number
        active: Whether user account is active
    """

    __tablename__ = "users"

    id = Column(String(36), primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False)
    role = Column(SQLEnum(UserRole), default=UserRole.PATIENT, nullable=False)
    phone = Column(String(20), nullable=True)
    active = Column(String(1), default="Y", nullable=False)

    # Relationships
    sent_messages = relationship(
        "ChatMessage",
        back_populates="sender",
        foreign_keys="ChatMessage.sender_id",
        cascade="all, delete-orphan",
    )
    conversations = relationship(
        "ChatConversation",
        secondary="conversation_participants",
        back_populates="participants",
    )
    presence = relationship("UserPresence", back_populates="user", uselist=False)

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email}, role={self.role})>"

    @property
    def is_staff(self) -> bool:
        """Check if user is staff member"""
        return self.role in (UserRole.STAFF, UserRole.ADMIN)

    @property
    def is_patient(self) -> bool:
        """Check if user is a patient"""
        return self.role == UserRole.PATIENT
