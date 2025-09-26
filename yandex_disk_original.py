import os
import httpx
import json
import logging
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from urllib.parse import urlencode, quote
from sqlalchemy.orm import Session

from ..core.config import settings
from ..models.yandex_disk_token import YandexDiskToken

logger = logging.getLogger(__name__)


class YandexDiskService:
    """Yandex Disk OAuth and file upload service"""
    
    def __init__(self):
        self.client_id = settings.YANDEX_DISK_CLIENT_ID
        self.client_secret = settings.YANDEX_DISK_CLIENT_SECRET
        self.redirect_uri = settings.YANDEX_DISK_REDIRECT_URI
        
        # Yandex OAuth URLs
        self.auth_url = "https://oauth.yandex.ru/authorize"
        self.token_url = "https://oauth.yandex.ru/token"
        
        # Yandex Disk API URLs
        self.api_base_url = "https://cloud-api.yandex.net/v1/disk"
        
        # OAuth scopes
        self.scopes = "cloud_api:disk.write cloud_api:disk.read"
        
        if not all([self.client_id, self.client_secret]):
            logger.warning("Yandex Disk OAuth credentials not configured")
    
    def get_authorization_url(self, state: Optional[str] = None) -> str:
        """
        Generate OAuth authorization URL for user to grant access
        
        Args:
            state: Optional state parameter for security
            
        Returns:
            Authorization URL
        """
        params = {
            "response_type": "code",
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "scope": self.scopes,
            "force_confirm": "true"  # Always ask for permission
        }
        
        if state:
            params["state"] = state
        
        auth_url = f"{self.auth_url}?{urlencode(params)}"
        logger.info(f"Generated authorization URL for client: {self.client_id}")
        
        return auth_url
    
    async def exchange_code_for_token(
        self, 
        authorization_code: str,
        db: Session,
        user_id: int
    ) -> Dict[str, Any]:
        """
        Exchange authorization code for access and refresh tokens
        
        Args:
            authorization_code: Authorization code from OAuth callback
            db: Database session
            user_id: User ID to associate tokens with
            
        Returns:
            Dictionary with token exchange result
        """
        try:
            logger.info(f"Exchanging authorization code for user: {user_id}")
            
            token_data = {
                "grant_type": "authorization_code",
                "code": authorization_code,
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "redirect_uri": self.redirect_uri
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.token_url,
                    data=token_data,
                    headers={"Content-Type": "application/x-www-form-urlencoded"}
                )
                
                if response.status_code != 200:
                    error_msg = f"Token exchange failed: {response.status_code} - {response.text}"
                    logger.error(error_msg)
                    return {"success": False, "error": error_msg}
                
                token_response = response.json()
                
                # Extract token information
                access_token = token_response.get("access_token")
                refresh_token = token_response.get("refresh_token")
                expires_in = token_response.get("expires_in", 3600)
                token_type = token_response.get("token_type", "Bearer")
                scope = token_response.get("scope", "")
                
                if not access_token:
                    return {"success": False, "error": "No access token in response"}
                
                # Calculate expiration time
                expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
                
                # Get user information
                user_info = await self._get_user_info(access_token)
                
                # Save or update token in database
                token_record = db.query(YandexDiskToken).filter(
                    YandexDiskToken.user_id == user_id
                ).first()
                
                if token_record:
                    # Update existing token
                    token_record.access_token = access_token
                    token_record.refresh_token = refresh_token
                    token_record.token_type = token_type
                    token_record.expires_at = expires_at.isoformat()
                    token_record.scope = scope
                    token_record.is_active = True
                    token_record.consecutive_failures = 0
                    
                    if user_info["success"]:
                        token_record.yandex_user_id = user_info.get("user_id")
                        token_record.yandex_username = user_info.get("username")
                        token_record.yandex_email = user_info.get("email")
                else:
                    # Create new token record
                    token_record = YandexDiskToken(
                        user_id=user_id,
                        access_token=access_token,
                        refresh_token=refresh_token,
                        token_type=token_type,
                        expires_at=expires_at.isoformat(),
                        scope=scope,
                        is_active=True,
                        yandex_user_id=user_info.get("user_id") if user_info["success"] else None,
                        yandex_username=user_info.get("username") if user_info["success"] else None,
                        yandex_email=user_info.get("email") if user_info["success"] else None
                    )
                    db.add(token_record)
                
                db.commit()
                
                logger.info(f"Successfully saved Yandex Disk tokens for user: {user_id}")
                
                return {
                    "success": True,
                    "access_token": access_token,
                    "expires_at": expires_at.isoformat(),
                    "user_info": user_info
                }
                
        except httpx.RequestError as e:
            error_msg = f"HTTP request failed: {e}"
            logger.error(error_msg)
            return {"success": False, "error": error_msg}
        except Exception as e:
            error_msg = f"Token exchange failed: {e}"
            logger.error(error_msg)
            return {"success": False, "error": error_msg}
    
    async def _get_user_info(self, access_token: str) -> Dict[str, Any]:
        """Get Yandex user information using access token"""
        try:
            headers = {"Authorization": f"Bearer {access_token}"}
            
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    "https://login.yandex.ru/info",
                    headers=headers
                )
                
                if response.status_code == 200:
                    user_data = response.json()
                    return {
                        "success": True,
                        "user_id": user_data.get("id"),
                        "username": user_data.get("login"),
                        "email": user_data.get("default_email"),
                        "display_name": user_data.get("display_name")
                    }
                else:
                    return {"success": False, "error": f"Failed to get user info: {response.status_code}"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def refresh_access_token(
        self, 
        token_record: YandexDiskToken,
        db: Session
    ) -> Dict[str, Any]:
        """
        Refresh access token using refresh token
        
        Args:
            token_record: YandexDiskToken database record
            db: Database session
            
        Returns:
            Dictionary with refresh result
        """
        if not token_record.refresh_token:
            return {"success": False, "error": "No refresh token available"}
        
        try:
            logger.info(f"Refreshing access token for user: {token_record.user_id}")
            
            token_data = {
                "grant_type": "refresh_token",
                "refresh_token": token_record.refresh_token,
                "client_id": self.client_id,
                "client_secret": self.client_secret
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.token_url,
                    data=token_data,
                    headers={"Content-Type": "application/x-www-form-urlencoded"}
                )
                
                if response.status_code != 200:
                    error_msg = f"Token refresh failed: {response.status_code} - {response.text}"
                    logger.error(error_msg)
                    return {"success": False, "error": error_msg}
                
                token_response = response.json()
                
                # Update token record
                token_record.access_token = token_response.get("access_token")
                if token_response.get("refresh_token"):
                    token_record.refresh_token = token_response.get("refresh_token")
                
                expires_in = token_response.get("expires_in", 3600)
                token_record.expires_at = (datetime.utcnow() + timedelta(seconds=expires_in)).isoformat()
                token_record.consecutive_failures = 0
                
                db.commit()
                
                logger.info(f"Successfully refreshed token for user: {token_record.user_id}")
                
                return {
                    "success": True,
                    "access_token": token_record.access_token,
                    "expires_at": token_record.expires_at
                }
                
        except Exception as e:
            error_msg = f"Token refresh failed: {e}"
            logger.error(error_msg)
            
            # Increment failure count
            token_record.consecutive_failures += 1
            if token_record.consecutive_failures >= 3:
                token_record.is_active = False
            
            token_record.last_error = error_msg
            db.commit()
            
            return {"success": False, "error": error_msg}
    
    async def get_valid_token(
        self, 
        user_id: int,
        db: Session
    ) -> Optional[YandexDiskToken]:
        """
        Get valid access token for user, refreshing if necessary
        
        Args:
            user_id: User ID
            db: Database session
            
        Returns:
            YandexDiskToken record with valid token, or None if unavailable
        """
        token_record = db.query(YandexDiskToken).filter(
            YandexDiskToken.user_id == user_id,
            YandexDiskToken.is_active == True
        ).first()
        
        if not token_record:
            logger.warning(f"No Yandex Disk token found for user: {user_id}")
            return None
        
        # Check if token is expired
        if token_record.expires_at:
            expires_at = datetime.fromisoformat(token_record.expires_at)
            if datetime.utcnow() >= expires_at - timedelta(minutes=5):  # Refresh 5 minutes early
                logger.info(f"Token expired for user {user_id}, attempting refresh")
                refresh_result = await self.refresh_access_token(token_record, db)
                if not refresh_result["success"]:
                    logger.error(f"Failed to refresh token for user {user_id}")
                    return None
        
        return token_record
    
    async def upload_file(
        self,
        user_id: int,
        local_file_path: str,
        remote_file_path: str,
        db: Session,
        make_public: bool = True
    ) -> Dict[str, Any]:
        """
        Upload file to user's Yandex Disk
        
        Args:
            user_id: User ID
            local_file_path: Path to local file
            remote_file_path: Path on Yandex Disk
            db: Database session
            make_public: Whether to make file public
            
        Returns:
            Dictionary with upload result
        """
        if not os.path.exists(local_file_path):
            return {"success": False, "error": "Local file not found"}
        
        # Get valid token
        token_record = await self.get_valid_token(user_id, db)
        if not token_record:
            return {"success": False, "error": "No valid Yandex Disk token"}
        
        try:
            file_size = os.path.getsize(local_file_path)
            logger.info(f"Uploading file to Yandex Disk: {remote_file_path} ({file_size} bytes)")
            
            headers = {"Authorization": f"Bearer {token_record.access_token}"}
            
            # Step 1: Get upload URL
            upload_url_params = {
                "path": remote_file_path,
                "overwrite": "true"
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.api_base_url}/resources/upload",
                    params=upload_url_params,
                    headers=headers
                )
                
                if response.status_code != 200:
                    error_msg = f"Failed to get upload URL: {response.status_code} - {response.text}"
                    logger.error(error_msg)
                    return {"success": False, "error": error_msg}
                
                upload_data = response.json()
                upload_url = upload_data.get("href")
                
                if not upload_url:
                    return {"success": False, "error": "No upload URL received"}
                
                # Step 2: Upload file
                with open(local_file_path, "rb") as file:
                    upload_response = await client.put(upload_url, content=file)
                
                if upload_response.status_code not in [201, 202]:
                    error_msg = f"File upload failed: {upload_response.status_code} - {upload_response.text}"
                    logger.error(error_msg)
                    return {"success": False, "error": error_msg}
                
                logger.info(f"File uploaded successfully: {remote_file_path}")
                
                # Step 3: Make file public if requested
                public_url = None
                if make_public:
                    public_result = await self._make_file_public(remote_file_path, headers, client)
                    if public_result["success"]:
                        public_url = public_result["public_url"]
                
                # Update statistics
                token_record.total_uploads += 1
                token_record.total_bytes_uploaded += file_size
                token_record.last_upload_at = datetime.utcnow().isoformat()
                db.commit()
                
                return {
                    "success": True,
                    "remote_file_path": remote_file_path,
                    "public_url": public_url,
                    "file_size": file_size,
                    "upload_timestamp": datetime.utcnow().isoformat()
                }
                
        except httpx.RequestError as e:
            error_msg = f"Upload HTTP request failed: {e}"
            logger.error(error_msg)
            self._record_error(token_record, error_msg, db)
            return {"success": False, "error": error_msg}
        except Exception as e:
            error_msg = f"Upload failed: {e}"
            logger.error(error_msg)
            self._record_error(token_record, error_msg, db)
            return {"success": False, "error": error_msg}
    
    async def _make_file_public(
        self, 
        file_path: str, 
        headers: Dict[str, str],
        client: httpx.AsyncClient
    ) -> Dict[str, Any]:
        """Make file public and get public URL"""
        try:
            publish_params = {"path": file_path}
            
            response = await client.put(
                f"{self.api_base_url}/resources/publish",
                params=publish_params,
                headers=headers
            )
            
            if response.status_code != 200:
                return {"success": False, "error": f"Failed to publish file: {response.status_code}"}
            
            # Get public URL
            response = await client.get(
                f"{self.api_base_url}/resources",
                params=publish_params,
                headers=headers
            )
            
            if response.status_code == 200:
                resource_data = response.json()
                public_url = resource_data.get("public_url")
                if public_url:
                    return {"success": True, "public_url": public_url}
            
            return {"success": False, "error": "Failed to get public URL"}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def create_folder(
        self,
        user_id: int,
        folder_path: str,
        db: Session
    ) -> Dict[str, Any]:
        """Create folder on Yandex Disk"""
        token_record = await self.get_valid_token(user_id, db)
        if not token_record:
            return {"success": False, "error": "No valid Yandex Disk token"}
        
        try:
            headers = {"Authorization": f"Bearer {token_record.access_token}"}
            params = {"path": folder_path}
            
            async with httpx.AsyncClient() as client:
                response = await client.put(
                    f"{self.api_base_url}/resources",
                    params=params,
                    headers=headers
                )
                
                if response.status_code in [201, 409]:  # 409 = already exists
                    return {"success": True, "folder_path": folder_path}
                else:
                    error_msg = f"Failed to create folder: {response.status_code} - {response.text}"
                    return {"success": False, "error": error_msg}
                    
        except Exception as e:
            error_msg = f"Folder creation failed: {e}"
            logger.error(error_msg)
            return {"success": False, "error": error_msg}
    
    def _record_error(self, token_record: YandexDiskToken, error_msg: str, db: Session):
        """Record error in token record"""
        token_record.last_error = error_msg
        token_record.consecutive_failures += 1
        
        if token_record.consecutive_failures >= 5:
            token_record.is_active = False
            logger.warning(f"Deactivating Yandex Disk token due to consecutive failures: {token_record.user_id}")
        
        db.commit()
    
    def generate_video_path(
        self, 
        token_record: YandexDiskToken,
        filename: str,
        create_date_folders: bool = True
    ) -> str:
        """
        Generate standardized path for video file on Yandex Disk
        
        Args:
            token_record: Token record with folder configuration
            filename: Video filename
            create_date_folders: Whether to create date-based subfolders
            
        Returns:
            Full path for file on Yandex Disk
        """
        base_path = token_record.full_folder_path
        
        if create_date_folders:
            date_folder = datetime.utcnow().strftime("%Y/%m")
            return f"{base_path}/{date_folder}/{filename}"
        else:
            return f"{base_path}/{filename}"


# Global service instance
yandex_disk_service = YandexDiskService()