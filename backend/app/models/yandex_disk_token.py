from sqlalchemy import Boolean, Column, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from .base import Base, TimestampMixin


class YandexDiskToken(Base, TimestampMixin):
    __tablename__ = "yandex_disk_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True)
    
    # OAuth tokens
    access_token = Column(Text, nullable=False)
    refresh_token = Column(Text, nullable=True)
    token_type = Column(String(50), default="Bearer", nullable=False)
    
    # Token metadata
    expires_at = Column(String(255), nullable=True)  # ISO datetime when token expires
    scope = Column(String(500), nullable=True)       # OAuth scopes granted
    
    # User's Yandex Disk configuration
    target_folder_path = Column(String(500), nullable=True)  # Path where videos are stored
    folder_name = Column(String(255), default="WB_video_cutter", nullable=False)
    
    # Account information
    yandex_user_id = Column(String(255), nullable=True)
    yandex_username = Column(String(255), nullable=True)
    yandex_email = Column(String(255), nullable=True)
    
    # Status and settings
    is_active = Column(Boolean, default=True, nullable=False)
    auto_create_folders = Column(Boolean, default=True, nullable=False)
    make_files_public = Column(Boolean, default=True, nullable=False)
    
    # Usage statistics
    total_uploads = Column(Integer, default=0, nullable=False)
    total_bytes_uploaded = Column(Integer, default=0, nullable=False)
    last_upload_at = Column(String(255), nullable=True)  # ISO datetime
    
    # Error tracking
    last_error = Column(Text, nullable=True)
    consecutive_failures = Column(Integer, default=0, nullable=False)
    
    # Request-based folder management
    request_counter = Column(Integer, default=0, nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="yandex_disk_token")

    @property
    def is_valid(self):
        """Check if token is still valid (basic check)"""
        return self.is_active and self.access_token is not None
    
    @property
    def full_folder_path(self):
        """Get the complete folder path for video storage"""
        if self.target_folder_path:
            return f"{self.target_folder_path.rstrip('/')}/{self.folder_name}"
        return f"/{self.folder_name}"
    
    def get_next_request_folder_name(self) -> str:
        """Get and increment request counter, return folder name"""
        self.request_counter += 1
        return f"Товар {self.request_counter}"

    def __repr__(self):
        return f"<YandexDiskToken(id={self.id}, user_id={self.user_id}, active={self.is_active})>"