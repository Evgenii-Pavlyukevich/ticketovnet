from sqlalchemy import Column, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
import enum

from .base import Base, TimestampMixin


class TaskStatus(enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress" 
    PROCESSING_EVENTS = "processing_events"
    QUEUED = "queued"
    DOWNLOADING_VIDEOS = "downloading_videos"
    UPLOADING_TO_YANDEX = "uploading_to_yandex"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskType(enum.Enum):
    TEXT_INPUT = "text_input"
    IMAGE_OCR = "image_ocr"


class Task(Base, TimestampMixin):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Task identification
    title = Column(String(255), nullable=True)
    description = Column(Text, nullable=True)
    
    # Task type and input data
    task_type = Column(Enum(TaskType), nullable=False)
    raw_input_text = Column(Text, nullable=True)  # Original text or OCR result
    input_file_path = Column(String(500), nullable=True)  # Path to uploaded image
    
    # Processing status
    status = Column(Enum(TaskStatus), default=TaskStatus.PENDING, nullable=False)
    error_message = Column(Text, nullable=True)
    
    # Processing results
    total_events_found = Column(Integer, default=0, nullable=False)
    total_events_selected = Column(Integer, default=0, nullable=False)
    total_subtasks = Column(Integer, default=0, nullable=False)
    
    # Progress tracking
    subtasks_completed = Column(Integer, default=0, nullable=False)
    subtasks_failed = Column(Integer, default=0, nullable=False)
    
    # Processing metadata
    processing_started_at = Column(String(255), nullable=True)  # ISO datetime
    processing_completed_at = Column(String(255), nullable=True)  # ISO datetime
    yandex_gpt_response_raw = Column(Text, nullable=True)  # Raw JSON response
    
    # Relationships
    user = relationship("User", back_populates="tasks")
    events = relationship("Event", back_populates="task", cascade="all, delete-orphan")
    subtasks = relationship("Subtask", back_populates="task", cascade="all, delete-orphan")

    @property
    def progress_percentage(self):
        """Calculate completion percentage"""
        if self.total_subtasks == 0:
            return 0
        return round((self.subtasks_completed / self.total_subtasks) * 100, 2)

    def __repr__(self):
        return f"<Task(id={self.id}, status='{self.status.value}', user_id={self.user_id})>"