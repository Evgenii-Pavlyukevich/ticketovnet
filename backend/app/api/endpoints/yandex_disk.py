from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from ...core.database import get_db
from ...models.user import User
from ...models.yandex_disk_token import YandexDiskToken
from ...services.yandex_disk import yandex_disk_service
from .auth import get_current_user

router = APIRouter()


class YandexDiskStatus(BaseModel):
    is_connected: bool
    username: Optional[str] = None
    email: Optional[str] = None
    folder_path: Optional[str] = None
    total_uploads: int = 0
    last_upload_at: Optional[str] = None


class FolderConfig(BaseModel):
    folder_name: str = "WB_video_cutter"
    target_folder_path: Optional[str] = None
    make_files_public: bool = True


@router.get("/status", response_model=YandexDiskStatus)
async def get_yandex_disk_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get current Yandex Disk connection status"""
    token_record = db.query(YandexDiskToken).filter(
        YandexDiskToken.user_id == current_user.id
    ).first()
    
    if not token_record or not token_record.is_valid:
        return YandexDiskStatus(is_connected=False)
    
    return YandexDiskStatus(
        is_connected=True,
        username=token_record.yandex_username,
        email=token_record.yandex_email,
        folder_path=token_record.full_folder_path,
        total_uploads=token_record.total_uploads,
        last_upload_at=token_record.last_upload_at
    )


@router.get("/auth/url")
async def get_authorization_url(
    current_user: User = Depends(get_current_user)
):
    """Get Yandex OAuth authorization URL"""
    state = f"user_{current_user.id}"  # Simple state for security
    auth_url = yandex_disk_service.get_authorization_url(state)
    
    return {
        "authorization_url": auth_url,
        "state": state,
        "instructions": "Visit the URL to grant access to your Yandex Disk"
    }


@router.get("/auth/callback")
async def oauth_callback(
    code: str = Query(..., description="Authorization code from Yandex"),
    state: Optional[str] = Query(None, description="State parameter"),
    error: Optional[str] = Query(None, description="Error from OAuth provider"),
    db: Session = Depends(get_db)
):
    """Handle OAuth callback from Yandex"""
    if error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"OAuth error: {error}"
        )
    
    if not code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Authorization code is required"
        )
    
    # Extract user ID from state (basic implementation)
    if not state or not state.startswith("user_"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid state parameter"
        )
    
    try:
        user_id = int(state.split("_")[1])
    except (IndexError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid state format"
        )
    
    # Exchange code for tokens
    token_result = await yandex_disk_service.exchange_code_for_token(
        authorization_code=code,
        db=db,
        user_id=user_id
    )
    
    if not token_result["success"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Token exchange failed: {token_result.get('error')}"
        )
    
    # Create default folder immediately after successful OAuth
    token_record = db.query(YandexDiskToken).filter(
        YandexDiskToken.user_id == user_id
    ).first()

    if token_record:
        # Create the default folder
        folder_path = token_record.full_folder_path
        folder_result = await yandex_disk_service.create_folder(
            user_id=user_id,
            folder_path=folder_path,
            db=db
        )

        if folder_result["success"]:
            redirect_url = "/settings?yandex_disk=connected&folder=created"
        else:
            redirect_url = "/settings?yandex_disk=connected&folder=failed"
    else:
        redirect_url = "/settings?yandex_disk=connected"

    # Redirect to settings page with success message
    return RedirectResponse(
        url=redirect_url,
        status_code=302
    )


@router.post("/configure")
async def configure_folder(
    config: FolderConfig,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Configure Yandex Disk folder settings"""
    token_record = db.query(YandexDiskToken).filter(
        YandexDiskToken.user_id == current_user.id
    ).first()
    
    if not token_record:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Yandex Disk not connected. Please connect first."
        )
    
    # Update configuration
    token_record.folder_name = config.folder_name
    token_record.target_folder_path = config.target_folder_path
    token_record.make_files_public = config.make_files_public
    
    db.commit()
    
    # Test folder creation
    folder_path = token_record.full_folder_path
    folder_result = await yandex_disk_service.create_folder(
        user_id=current_user.id,
        folder_path=folder_path,
        db=db
    )
    
    if not folder_result["success"]:
        return {
            "success": False,
            "message": "Configuration saved but folder creation failed",
            "error": folder_result.get("error"),
            "folder_path": folder_path
        }
    
    return {
        "success": True,
        "message": "Yandex Disk folder configured successfully",
        "folder_path": folder_path,
        "settings": {
            "folder_name": config.folder_name,
            "target_folder_path": config.target_folder_path,
            "make_files_public": config.make_files_public
        }
    }


@router.post("/disconnect")
async def disconnect_yandex_disk(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Disconnect Yandex Disk integration"""
    token_record = db.query(YandexDiskToken).filter(
        YandexDiskToken.user_id == current_user.id
    ).first()
    
    if not token_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No Yandex Disk connection found"
        )
    
    # Deactivate token instead of deleting (for audit purposes)
    token_record.is_active = False
    token_record.access_token = None
    token_record.refresh_token = None
    
    db.commit()
    
    return {
        "success": True,
        "message": "Yandex Disk disconnected successfully"
    }


@router.get("/test")
async def test_yandex_disk_connection(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Test Yandex Disk connection and permissions"""
    token_record = await yandex_disk_service.get_valid_token(current_user.id, db)
    
    if not token_record:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No valid Yandex Disk token found"
        )
    
    # Test folder access
    folder_path = token_record.full_folder_path
    folder_result = await yandex_disk_service.create_folder(
        user_id=current_user.id,
        folder_path=folder_path,
        db=db
    )
    
    return {
        "success": True,
        "message": "Yandex Disk connection test successful",
        "token_valid": True,
        "folder_accessible": folder_result["success"],
        "folder_path": folder_path,
        "test_timestamp": token_record.updated_at
    }