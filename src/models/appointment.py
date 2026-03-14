"""
Appointment model for scheduling system integration
"""

from enum import Enum
from datetime import datetime, timezone, timedelta
from sqlalchemy import Column, String, DateTime, Enum as SQLEnum, ForeignKey
from sqlalchemy.orm import relationship

from src.database import Base
from src.models import TimestampMixin


class AppointmentStatus(str, Enum):
    """Appointment status enumeration"""

    SCHEDULED = "scheduled"
    RESCHEDULED = "rescheduled"
    CANCELED = "canceled"
    COMPLETED = "completed"


class Appointment(Base, TimestampMixin):
    """
    Appointment model representing a scheduled dental appointment
    
    Attributes:
        id: Unique appointment identifier
        patient_id: Reference to patient user
        provider_id: Reference to dentist staff user
        scheduled_time: Appointment date and time
        service_type: Type of dental service
        status: Current appointment status
        reschedule_deadline: 24-hour deadline for rescheduling
    """

    __tablename__ = "appointments"

    id = Column(String(36), primary_key=True, index=True)
    patient_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    provider_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    scheduled_time = Column(DateTime(timezone=True), nullable=False, index=True)
    service_type = Column(String(100), nullable=False)
    status = Column(
        SQLEnum(AppointmentStatus), default=AppointmentStatus.SCHEDULED, nullable=False
    )
    notes = Column(String(1000), nullable=True)

    # Relationships
    patient = relationship(
        "User", foreign_keys=[patient_id], backref="appointments_as_patient"
    )
    provider = relationship(
        "User", foreign_keys=[provider_id], backref="appointments_as_provider"
    )
    conversation = relationship(
        "ChatConversation", back_populates="appointment", uselist=False
    )

    def __repr__(self) -> str:
        return (
            f"<Appointment(id={self.id}, patient={self.patient_id}, "
            f"time={self.scheduled_time}, status={self.status})>"
        )

    @property
    def is_reschedule_allowed(self) -> bool:
        """
        Check if appointment can still be rescheduled (24-hour rule).
        
        Returns:
            bool: True if appointment is more than 24 hours away
        """
        time_until = self.scheduled_time - datetime.now(timezone.utc)
        return time_until > timedelta(hours=24)

    @property
    def is_cancellation_allowed(self) -> bool:
        """
        Check if appointment can still be canceled (24-hour rule).
        
        Returns:
            bool: True if appointment is more than 24 hours away
        """
        time_until = self.scheduled_time - datetime.now(timezone.utc)
        return time_until > timedelta(hours=24)

    @property
    def hours_until_appointment(self) -> float:
        """
        Calculate hours until appointment.
        
        Returns:
            float: Hours until appointment (can be negative if in past)
        """
        time_until = self.scheduled_time - datetime.now(timezone.utc)
        return time_until.total_seconds() / 3600

    @property
    def action_deadline(self) -> datetime:
        """
        Get the deadline for rescheduling/cancellation (24 hours before).
        
        Returns:
            datetime: Deadline timestamp in UTC
        """
        return self.scheduled_time - timedelta(hours=24)
