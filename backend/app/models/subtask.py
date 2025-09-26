from sqlalchemy import Boolean, Column, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
import enum

from .base import Base, TimestampMixin


class SubtaskStatus(enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    LOGGING_IN = "logging_in"
    FINDING_CAMERA = "finding_camera"
    NAVIGATING_ARCHIVE = "navigating_archive"
    SETTING_TIME_RANGE = "setting_time_range"
    DOWNLOADING_VIDEO = "downloading_video"
    UPLOADING_TO_STORAGE = "uploading_to_storage"
    UPLOADING_TO_YANDEX_DISK = "uploading_to_yandex_disk"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"


class SubtaskErrorType(enum.Enum):
    AUTHENTICATION_FAILED = "authentication_failed"
    CAMERA_NOT_FOUND = "camera_not_found"
    ARCHIVE_UNAVAILABLE = "archive_unavailable"
    VIDEO_NOT_FOUND = "video_not_found"
    DOWNLOAD_FAILED = "download_failed"
    UPLOAD_FAILED = "upload_failed"
    YANDEX_DISK_ERROR = "yandex_disk_error"
    BROWSER_ERROR = "browser_error"
    TIMEOUT_ERROR = "timeout_error"
    UNKNOWN_ERROR = "unknown_error"


class Subtask(Base, TimestampMixin):
    __tablename__ = "subtasks"

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("tasks.id"), nullable=False)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False)
    camera_id = Column(Integer, ForeignKey("cameras.id"), nullable=False)
    
    # Video processing details
    video_date = Column(String(10), nullable=False)    # "ДД.ММ.ГГГГ"
    video_start_time = Column(String(5), nullable=False)  # "ЧЧ:ММ"
    video_end_time = Column(String(5), nullable=False)    # "ЧЧ:ММ"
    
    # Processing status
    status = Column(Enum(SubtaskStatus), default=SubtaskStatus.PENDING, nullable=False)
    error_type = Column(Enum(SubtaskErrorType), nullable=True)
    error_message = Column(Text, nullable=True)
    error_details = Column(Text, nullable=True)  # Stack trace, browser logs, etc.
    
    # Retry logic
    retry_count = Column(Integer, default=0, nullable=False)
    max_retries = Column(Integer, default=3, nullable=False)
    
    # File handling
    original_filename = Column(String(500), nullable=True)  # From ipeye.ru
    processed_filename = Column(String(500), nullable=True)  # Renamed file
    local_file_path = Column(String(500), nullable=True)     # Local temp path
    object_storage_path = Column(String(500), nullable=True) # Yandex Object Storage path
    yandex_disk_path = Column(String(500), nullable=True)    # User's Yandex Disk path
    public_link = Column(String(500), nullable=True)         # Final public link
    
    # File metadata
    file_size_bytes = Column(Integer, nullable=True)
    video_duration_seconds = Column(Integer, nullable=True)
    
    # Processing timing
    processing_started_at = Column(String(255), nullable=True)  # ISO datetime
    processing_completed_at = Column(String(255), nullable=True)  # ISO datetime
    download_duration_seconds = Column(Integer, nullable=True)
    upload_duration_seconds = Column(Integer, nullable=True)
    
    # Celery task tracking
    celery_task_id = Column(String(255), nullable=True, index=True)
    
    # Request-based folder structure
    request_folder_name = Column(String(255), nullable=True)  # "Товар N"
    is_client_service_video = Column(Boolean, default=False, nullable=False)
    interaction_session_id = Column(String(36), nullable=True)  # UUID for grouped client interactions
    
    # Paired event references for client service videos
    video_start_source_event_id = Column(Integer, ForeignKey("events.id"), nullable=True)
    video_end_source_event_id = Column(Integer, ForeignKey("events.id"), nullable=True)
    
    # Relationships
    task = relationship("Task", back_populates="subtasks")
    event = relationship("Event", foreign_keys=[event_id])
    camera = relationship("Camera", back_populates="subtasks")
    
    # Client service event references
    start_source_event = relationship(
        "Event",
        foreign_keys=[video_start_source_event_id]
    )
    end_source_event = relationship(
        "Event",
        foreign_keys=[video_end_source_event_id]
    )

    @property
    def can_retry(self):
        """Check if subtask can be retried"""
        return self.retry_count < self.max_retries and self.status == SubtaskStatus.FAILED
    
    @property
    def video_filename(self):
        """Generate video filename based on event description and timestamp"""
        if self.is_client_service_video and self.start_source_event and self.end_source_event:
            # For paired client service videos, use more descriptive naming
            start_desc = self.start_source_event.description[:20]
            end_desc = self.end_source_event.description[:20]
            clean_start = "".join(c for c in start_desc if c.isalnum() or c in (' ', '-', '_')).strip().replace(' ', '_')
            clean_end = "".join(c for c in end_desc if c.isalnum() or c in (' ', '-', '_')).strip().replace(' ', '_')
            
            return f"{clean_start}_{clean_end}_{self.video_date}_{self.video_start_time.replace(':', '-')}.mp4"
        elif not self.event:
            return f"video_{self.video_date}_{self.video_start_time.replace(':', '-')}.mp4"
        else:
            # Standard individual event filename
            clean_desc = "".join(c for c in self.event.description if c.isalnum() or c in (' ', '-', '_')).strip()
            clean_desc = clean_desc.replace(' ', '_')[:50]  # Limit length
            
            return f"{clean_desc}_{self.video_date}_{self.video_start_time.replace(':', '-')}.mp4"
    
    @property
    def full_yandex_disk_path(self):
        """Generate full Yandex Disk path including request folder and client service subfolder"""
        if not self.request_folder_name:
            # Fallback to old behavior
            return self.yandex_disk_path
        
        # Start with WB_video_cutter base folder, then add request folder
        base_path = f"/WB_video_cutter/{self.request_folder_name}"
        
        if self.is_client_service_video:
            base_path += "/Работа с клиентом"
        
        filename = self.video_filename
        return f"{base_path}/{filename}"

    def __repr__(self):
        return f"<Subtask(id={self.id}, status='{self.status.value}', camera_id={self.camera_id})>"