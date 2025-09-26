from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel

from ...core.database import get_db
from ...models.user import User
from ...models.camera import Camera
from .auth import get_current_user

router = APIRouter()


class CameraCreate(BaseModel):
    name: str
    display_name: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None


class CameraResponse(BaseModel):
    id: int
    name: str
    display_name: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    is_active: bool
    total_requests: int
    
    class Config:
        from_attributes = True


@router.get("/", response_model=List[CameraResponse])
async def get_user_cameras(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all cameras for current user"""
    cameras = db.query(Camera).filter(Camera.user_id == current_user.id).all()
    return cameras


@router.post("/", response_model=CameraResponse)
async def create_camera(
    camera_data: CameraCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new camera configuration"""
    new_camera = Camera(
        user_id=current_user.id,
        name=camera_data.name,
        display_name=camera_data.display_name or camera_data.name,
        description=camera_data.description,
        location=camera_data.location,
        is_active=True
    )
    
    db.add(new_camera)
    db.commit()
    db.refresh(new_camera)
    
    return new_camera