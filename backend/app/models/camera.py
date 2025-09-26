from sqlalchemy import Boolean, Column, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from .base import Base, TimestampMixin


class Camera(Base, TimestampMixin):
    __tablename__ = "cameras"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Camera identification (exact name from ipeye.ru)
    name = Column(String(255), nullable=False, index=True)
    display_name = Column(String(255), nullable=True)  # User-friendly name
    
    # Camera configuration
    is_active = Column(Boolean, default=True, nullable=False)
    description = Column(Text, nullable=True)
    
    # Location/zone information
    location = Column(String(255), nullable=True)  # e.g., "Выдача", "Клиентская зона", "Склад"
    
    # Usage statistics
    total_requests = Column(Integer, default=0, nullable=False)
    last_used_at = Column(String(255), nullable=True)  # ISO datetime string
    
    # Relationships
    user = relationship("User", back_populates="cameras")
    subtasks = relationship("Subtask", back_populates="camera")

    def __repr__(self):
        return f"<Camera(id={self.id}, name='{self.name}', user_id={self.user_id})>"