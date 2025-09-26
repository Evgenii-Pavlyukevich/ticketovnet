from sqlalchemy import Boolean, Column, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from .base import Base, TimestampMixin


class Event(Base, TimestampMixin):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("tasks.id"), nullable=False)
    
    # Event data extracted by YandexGPT
    event_date = Column(String(10), nullable=False)  # "ДД.ММ.ГГГГ"
    event_time = Column(String(5), nullable=False)   # "ЧЧ:ММ"
    description = Column(Text, nullable=False)
    
    # User selection status
    is_selected = Column(Boolean, default=False, nullable=False)
    
    # Processing metadata
    extracted_order = Column(Integer, nullable=False)  # Order in YandexGPT response
    confidence_score = Column(String(50), nullable=True)  # If available from AI
    
    # Event categorization and pairing for client service events
    event_category = Column(String(50), nullable=False, default="general")  # "client_service" or "general"
    paired_with_event_id = Column(Integer, ForeignKey("events.id"), nullable=True)  # For pairing client service events
    
    # Video time range calculation (±1 minute from event time)
    video_start_time = Column(String(5), nullable=True)  # Calculated start time
    video_end_time = Column(String(5), nullable=True)    # Calculated end time
    
    # Relationships
    task = relationship("Task", back_populates="events")
    subtask = relationship(
        "Subtask", 
        foreign_keys="Subtask.event_id",
        uselist=False,
        cascade="all, delete-orphan"
    )
    
    # Client service event pairing relationships
    paired_with_event = relationship(
        "Event",
        foreign_keys=[paired_with_event_id],
        remote_side="Event.id",
        uselist=False
    )
    
    # Subtasks that use this event as start/end source for paired videos
    # Note: Removing back_populates to avoid relationship conflicts - access via queries instead

    @property
    def datetime_string(self):
        """Return formatted datetime string for display"""
        return f"{self.event_date} {self.event_time}"
    
    def __repr__(self):
        return f"<Event(id={self.id}, date='{self.event_date}', time='{self.event_time}', selected={self.is_selected})>"