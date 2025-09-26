from sqlalchemy import Boolean, Column, Integer, String, Text
from sqlalchemy.orm import relationship

from .base import Base, TimestampMixin


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    
    # Account status
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    
    # Onboarding status
    onboarding_completed = Column(Boolean, default=False, nullable=False)
    
    # Additional profile information
    company_name = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    
    # Settings
    notification_settings = Column(Text, nullable=True)  # JSON string
    timezone = Column(String(50), default="UTC", nullable=False)
    
    # Relationships
    cameras = relationship("Camera", back_populates="user", cascade="all, delete-orphan")
    tasks = relationship("Task", back_populates="user", cascade="all, delete-orphan")
    yandex_disk_token = relationship(
        "YandexDiskToken", 
        back_populates="user", 
        uselist=False,
        cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<User(id={self.id}, email='{self.email}')>"