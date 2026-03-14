"""
User presence tracking model
"""

from enum import Enum
from sqlalchemy import Column, String, Enum as SQLEnum, ForeignKey
from sqlalchemy.orm import relationship

from src.database import Base
from src.models import TimestampMixin


class PresenceStatus(str, Enum):
    """User presence status enumeration"""

    ONLINE = "online"
    AWAY = "away"
    OFFLINE = "offline"


class UserPresence(Base, TimestampMixin):
    """
    User presence tracking for real-time status updates
    
    Attributes:
        id: Unique presence record identifier
        user_id: Reference to user
        status: Current presence status (online/away/offline)
        device_info: Optional device/browser information
        last_activity: Last activity timestamp (implicit in updated_at)
    """

    __tablename__ = "presence"

    id = Column(String(36), primary_key=True, index=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, unique=True, index=True)
    status = Column(SQLEnum(PresenceStatus), default=PresenceStatus.OFFLINE, nullable=False)
    device_info = Column(String(255), nullable=True)

    # Relationships
    user = relationship("User", back_populates="presence")

    def __repr__(self) -> str:
        return f"<UserPresence(user={self.user_id}, status={self.status})>"

    def is_online(self) -> bool:
        """Check if user is online"""
        return self.status == PresenceStatus.ONLINE

    def is_away(self) -> bool:
        """Check if user is away"""
        return self.status == PresenceStatus.AWAY

    def is_offline(self) -> bool:
        """Check if user is offline"""
        return self.status == PresenceStatus.OFFLINE

    def set_online(self):
        """Set status to online"""
        self.status = PresenceStatus.ONLINE

    def set_away(self):
        """Set status to away"""
        self.status = PresenceStatus.AWAY

    def set_offline(self):
        """Set status to offline"""
        self.status = PresenceStatus.OFFLINE
