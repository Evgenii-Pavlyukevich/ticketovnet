import os
import httpx
import json
import logging
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from urllib.parse import urlencode, quote
from sqlalchemy.orm import Session
import asyncio

from ..core.config import settings
from ..models.yandex_disk_token import YandexDiskToken

logger = logging.getLogger(__name__)


class YandexDiskService:
    """Yandex Disk OAuth and file upload service with robust error handling"""
    
    def __init__(self):
        self.client_id = settings.YANDEX_DISK_CLIENT_ID
        self.client_secret = settings.YANDEX_DISK_CLIENT_SECRET
        self.redirect_uri = settings.YANDEX_DISK_REDIRECT_URI
        
        # Yandex OAuth URLs
        self.auth_url = "https://oauth.yandex.ru/authorize"
        self.token_url = "https://oauth.yandex.ru/token"
        
        # Yandex Disk API URLs
        self.api_base_url = "https://cloud-api.yandex.net/v1/disk"
        
        # OAuth scopes - using defaults from application registration
        self.scopes = None
        
        # Timeout configuration for different operations
        self.TIMEOUT_CONFIG = {
            "connect": 10.0,      # Connection timeout
            "read": 30.0,         # Read timeout for normal operations
            "write": 300.0,       # Write timeout for uploads (5 minutes)
            "pool": 60.0          # Connection pool timeout
        }
        
        # File size thresholds for timeout adjustment
        self.SIZE_THRESHOLDS = {
            "small": 1 * 1024 * 1024,      # 1 MB
            "medium": 10 * 1024 * 1024,    # 10 MB
            "large": 50 * 1024 * 1024,     # 50 MB
            "xlarge": 100 * 1024 * 1024    # 100 MB
        }
        
        if not all([self.client_id, self.client_secret]):
            logger.warning("Yandex Disk OAuth credentials not configured")
    
    def _get_timeout_for_file_size(self, file_size: int) -> httpx.Timeout:
        """
        Calculate appropriate timeout based on file size
        
        Args:
            file_size: File size in bytes
            
        Returns:
            httpx.Timeout object with appropriate settings
        """
        # Base timeout values
        connect_timeout = self.TIMEOUT_CONFIG["connect"]
        read_timeout = self.TIMEOUT_CONFIG["read"]
        
        # Calculate write timeout based on file size
        # Assume minimum upload speed of 100 KB/s for timeout calculation
        min_upload_speed = 100 * 1024  # 100 KB/s
        estimated_upload_time = file_size / min_upload_speed
        
        # Add 60 seconds buffer for response processing
        write_timeout = max(
            estimated_upload_time + 60,
            self.TIMEOUT_CONFIG["write"]
        )
        
        # Cap at 30 minutes for very large files
        write_timeout = min(write_timeout, 1800.0)
        
        logger.info(f"Timeout for {file_size} bytes: write={write_timeout:.1f}s")
        
        return httpx.Timeout(
            connect=connect_timeout,
            read=read_timeout,
            write=write_timeout,
            pool=self.TIMEOUT_CONFIG["pool"]
        )
    
    async def create_folder(
        self,
        user_id: int,
        folder_path: str,
        db: Session
    ) -> Dict[str, Any]:
        """
        Create a folder on user's Yandex Disk
        
        Args:
            user_id: User ID
            folder_path: Path to folder (e.g., "/Товар 1" or "/Товар 1/Работа с клиентом")
            db: Database session
            
        Returns:
            Dictionary with creation result
        """
        # Get valid token
        token_record = await self.get_valid_token(user_id, db)
        if not token_record:
            return {"success": False, "error": "No valid Yandex Disk token"}
        
        # Encode folder path for URL
        encoded_path = quote(folder_path.encode('utf-8'))
        
        headers = {"Authorization": f"OAuth {token_record.access_token}"}
        
        try:
            timeout = httpx.Timeout(30.0)
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.put(
                    f"{self.api_base_url}/resources",
                    params={"path": encoded_path},
                    headers=headers
                )
                
                if response.status_code == 201:
                    logger.info(f"Successfully created folder: {folder_path}")
                    return {
                        "success": True,
                        "folder_path": folder_path,
                        "created": True
                    }
                elif response.status_code == 409:
                    # Folder already exists
                    logger.info(f"Folder already exists: {folder_path}")
                    return {
                        "success": True,
                        "folder_path": folder_path,
                        "created": False
                    }
                else:
                    error_msg = f"Failed to create folder {folder_path}: {response.status_code} - {response.text}"
                    logger.error(error_msg)
                    return {"success": False, "error": error_msg}
                
        except Exception as e:
            error_msg = f"Exception creating folder {folder_path}: {str(e)}"
            logger.error(error_msg)
            return {"success": False, "error": error_msg}
    
    async def upload_file_with_folder_structure(
        self,
        user_id: int,
        local_file_path: str,
        subtask,  # Subtask model instance
        db: Session,
        make_public: bool = True
    ) -> Dict[str, Any]:
        """
        Upload file to user's Yandex Disk using request-based folder structure
        
        Args:
            user_id: User ID
            local_file_path: Path to local file
            subtask: Subtask model instance with folder structure info
            db: Database session
            make_public: Whether to make file public
            
        Returns:
            Dictionary with upload result
        """
        try:
            # Use the subtask's full Yandex Disk path method
            if hasattr(subtask, 'full_yandex_disk_path'):
                remote_file_path = subtask.full_yandex_disk_path
            else:
                # Fallback to old behavior
                filename = subtask.video_filename if hasattr(subtask, 'video_filename') else os.path.basename(local_file_path)
                remote_file_path = f"/{filename}"
            
            logger.info(f"Uploading to Yandex Disk path: {remote_file_path}")
            
            # Create necessary folders if request folder is specified
            if subtask.request_folder_name:
                # Create base WB_video_cutter folder first
                wb_folder_result = await self.create_folder(user_id, "/WB_video_cutter", db)
                if not wb_folder_result["success"]:
                    return {"success": False, "error": f"Failed to create WB_video_cutter folder: {wb_folder_result['error']}"}
                
                # Create request folder (e.g., "/WB_video_cutter/Товар 1")
                base_folder_path = f"/WB_video_cutter/{subtask.request_folder_name}"
                folder_result = await self.create_folder(user_id, base_folder_path, db)
                if not folder_result["success"]:
                    return {"success": False, "error": f"Failed to create request folder: {folder_result['error']}"}
                
                # Create client service subfolder if needed
                if subtask.is_client_service_video:
                    client_service_folder_path = f"/WB_video_cutter/{subtask.request_folder_name}/Работа с клиентом"
                    subfolder_result = await self.create_folder(user_id, client_service_folder_path, db)
                    if not subfolder_result["success"]:
                        return {"success": False, "error": f"Failed to create client service folder: {subfolder_result['error']}"}
                    
                    logger.info(f"Created folder structure for client service video: {client_service_folder_path}")
                else:
                    logger.info(f"Created folder structure for general video: {base_folder_path}")
            
            # Upload file using existing upload method
            upload_result = await self.upload_file(
                user_id=user_id,
                local_file_path=local_file_path,
                remote_file_path=remote_file_path,
                db=db,
                make_public=make_public
            )
            
            # Add folder structure info to result
            if upload_result["success"]:
                upload_result["folder_structure"] = {
                    "request_folder": subtask.request_folder_name,
                    "is_client_service": subtask.is_client_service_video,
                    "full_path": remote_file_path
                }
            
            return upload_result
            
        except Exception as e:
            error_msg = f"Exception uploading file with folder structure: {str(e)}"
            logger.error(error_msg)
            return {"success": False, "error": error_msg}
    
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
            "force_confirm": "true"
        }
        
        if self.scopes:
            params["scope"] = self.scopes
        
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
        """Exchange authorization code for access and refresh tokens"""
        try:
            logger.info(f"Exchanging authorization code for user: {user_id}")
            
            token_data = {
                "grant_type": "authorization_code",
                "code": authorization_code,
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "redirect_uri": self.redirect_uri
            }
            
            timeout = httpx.Timeout(30.0)
            async with httpx.AsyncClient(timeout=timeout) as client:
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
                
                access_token = token_response.get("access_token")
                refresh_token = token_response.get("refresh_token")
                expires_in = token_response.get("expires_in", 3600)
                token_type = token_response.get("token_type", "Bearer")
                scope = token_response.get("scope", "")
                
                if not access_token:
                    return {"success": False, "error": "No access token in response"}
                
                expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
                
                # Get user information
                user_info = await self._get_user_info(access_token)
                
                # Save or update token in database
                token_record = db.query(YandexDiskToken).filter(
                    YandexDiskToken.user_id == user_id
                ).first()
                
                if token_record:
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
                
        except Exception as e:
            error_msg = f"Token exchange failed: {e}"
            logger.error(error_msg)
            return {"success": False, "error": error_msg}
    
    async def _get_user_info(self, access_token: str) -> Dict[str, Any]:
        """Get Yandex user information using access token"""
        try:
            headers = {"Authorization": f"Bearer {access_token}"}
            timeout = httpx.Timeout(30.0)
            
            async with httpx.AsyncClient(timeout=timeout) as client:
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
        """Refresh access token using refresh token"""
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
            
            timeout = httpx.Timeout(30.0)
            async with httpx.AsyncClient(timeout=timeout) as client:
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
        """Get valid access token for user, refreshing if necessary"""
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
            if datetime.utcnow() >= expires_at - timedelta(minutes=5):
                logger.info(f"Token expired for user {user_id}, attempting refresh")
                refresh_result = await self.refresh_access_token(token_record, db)
                if not refresh_result["success"]:
                    logger.error(f"Failed to refresh token for user {user_id}")
                    return None
        
        return token_record
    
    async def _verify_file_exists(
        self,
        file_path: str,
        headers: Dict[str, str]
    ) -> bool:
        """
        Verify if a file exists on Yandex Disk
        
        Args:
            file_path: Path on Yandex Disk
            headers: Authorization headers
            
        Returns:
            True if file exists, False otherwise
        """
        try:
            timeout = httpx.Timeout(30.0)
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.get(
                    f"{self.api_base_url}/resources",
                    params={"path": file_path},
                    headers=headers
                )
                
                if response.status_code == 200:
                    resource_data = response.json()
                    # Check if it's a file and has size > 0
                    if resource_data.get("type") == "file" and resource_data.get("size", 0) > 0:
                        logger.info(f"File verified on Yandex Disk: {file_path} ({resource_data.get('size')} bytes)")
                        return True
                
                return False
                
        except Exception as e:
            logger.warning(f"Failed to verify file existence: {e}")
            return False
    
    async def upload_file(
        self,
        user_id: int,
        local_file_path: str,
        remote_file_path: str,
        db: Session,
        make_public: bool = True
    ) -> Dict[str, Any]:
        """
        Upload file to user's Yandex Disk with robust error handling
        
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
        
        file_size = os.path.getsize(local_file_path)
        
        # Maximum retry attempts
        max_retries = 3
        retry_count = 0
        
        while retry_count < max_retries:
            try:
                logger.info(f"Upload attempt {retry_count + 1}/{max_retries} for file: {remote_file_path} ({file_size} bytes)")
                
                # Get fresh token for each attempt (handles token refresh)
                if retry_count > 0:
                    token_record = await self.get_valid_token(user_id, db)
                    if not token_record:
                        return {"success": False, "error": "No valid Yandex Disk token after retry"}
                
                # Create fresh headers with current token
                headers = {"Authorization": f"OAuth {token_record.access_token}"}
                
                # Step 1: Check if file already exists (might be from previous timeout)
                if retry_count > 0:  # Only check on retries
                    file_exists = await self._verify_file_exists(remote_file_path, headers)
                    if file_exists:
                        logger.info(f"File already exists on Yandex Disk (likely from previous attempt): {remote_file_path}")
                        
                        # File uploaded successfully in previous attempt
                        # Update statistics
                        token_record.total_uploads += 1
                        token_record.total_bytes_uploaded += file_size
                        token_record.last_upload_at = datetime.utcnow().isoformat()
                        db.commit()
                        
                        # Make public if requested
                        public_url = None
                        if make_public:
                            timeout = httpx.Timeout(30.0)
                            async with httpx.AsyncClient(timeout=timeout) as client:
                                public_result = await self._make_file_public(remote_file_path, headers, client)
                                if public_result["success"]:
                                    public_url = public_result["public_url"]
                        
                        return {
                            "success": True,
                            "remote_file_path": remote_file_path,
                            "public_url": public_url,
                            "file_size": file_size,
                            "upload_timestamp": datetime.utcnow().isoformat(),
                            "recovered_from_timeout": True
                        }
                
                # Step 2: Get upload URL
                upload_url_params = {
                    "path": remote_file_path,
                    "overwrite": "true"
                }
                
                # Use standard timeout for getting upload URL
                timeout = httpx.Timeout(30.0)
                async with httpx.AsyncClient(timeout=timeout) as client:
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
                
                # Step 3: Upload file with appropriate timeout
                upload_timeout = self._get_timeout_for_file_size(file_size)
                
                # Read file content
                with open(local_file_path, "rb") as file:
                    file_content = file.read()
                
                logger.info(f"Starting file upload to Yandex Disk (timeout: {upload_timeout.write}s)")
                
                # Perform upload with custom timeout
                async with httpx.AsyncClient(timeout=upload_timeout) as upload_client:
                    try:
                        upload_response = await upload_client.put(
                            upload_url,
                            content=file_content,
                            headers={"Connection": "keep-alive"}
                        )
                        
                        if upload_response.status_code not in [201, 202]:
                            error_msg = f"Upload failed with status: {upload_response.status_code}"
                            logger.error(error_msg)
                            
                            # Don't retry on explicit failure
                            return {"success": False, "error": error_msg}
                        
                        logger.info(f"File uploaded successfully: {remote_file_path}")
                        
                    except httpx.TimeoutException as timeout_error:
                        logger.warning(f"Upload timeout occurred: {timeout_error}")
                        
                        # Wait a bit for Yandex to process
                        await asyncio.sleep(5)
                        
                        # Verify if file was actually uploaded despite timeout
                        file_exists = await self._verify_file_exists(remote_file_path, headers)
                        if file_exists:
                            logger.info(f"File successfully uploaded despite timeout: {remote_file_path}")
                            # Continue to make public and return success
                        else:
                            # File really didn't upload, retry
                            retry_count += 1
                            if retry_count < max_retries:
                                logger.info(f"File not found after timeout, retrying... (attempt {retry_count + 1}/{max_retries})")
                                await asyncio.sleep(2 ** retry_count)  # Exponential backoff
                                continue
                            else:
                                return {"success": False, "error": "Upload failed after timeout and verification"}
                    
                    except httpx.RequestError as req_error:
                        logger.warning(f"Request error during upload: {req_error}")
                        
                        # Check if file was uploaded despite error
                        await asyncio.sleep(5)
                        file_exists = await self._verify_file_exists(remote_file_path, headers)
                        if file_exists:
                            logger.info(f"File uploaded despite request error: {remote_file_path}")
                            # Continue to make public and return success
                        else:
                            retry_count += 1
                            if retry_count < max_retries:
                                logger.info(f"Retrying after request error... (attempt {retry_count + 1}/{max_retries})")
                                await asyncio.sleep(2 ** retry_count)
                                continue
                            else:
                                return {"success": False, "error": f"Upload failed: {req_error}"}
                
                # Step 4: Make file public if requested
                public_url = None
                if make_public:
                    timeout = httpx.Timeout(30.0)
                    async with httpx.AsyncClient(timeout=timeout) as client:
                        public_result = await self._make_file_public(remote_file_path, headers, client)
                        if public_result["success"]:
                            public_url = public_result["public_url"]
                
                # Update statistics
                token_record.total_uploads += 1
                token_record.total_bytes_uploaded += file_size
                token_record.last_upload_at = datetime.utcnow().isoformat()
                token_record.consecutive_failures = 0  # Reset failure counter on success
                db.commit()
                
                return {
                    "success": True,
                    "remote_file_path": remote_file_path,
                    "public_url": public_url,
                    "file_size": file_size,
                    "upload_timestamp": datetime.utcnow().isoformat(),
                    "retry_count": retry_count
                }
                
            except Exception as e:
                logger.error(f"Unexpected error during upload: {e}")
                retry_count += 1
                if retry_count < max_retries:
                    logger.info(f"Retrying after unexpected error... (attempt {retry_count + 1}/{max_retries})")
                    await asyncio.sleep(2 ** retry_count)
                    continue
                else:
                    error_msg = f"Upload failed after {max_retries} attempts: {e}"
                    logger.error(error_msg)
                    self._record_error(token_record, error_msg, db)
                    return {"success": False, "error": error_msg}
        
        # Should not reach here, but just in case
        return {"success": False, "error": "Upload failed after all retries"}
    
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
            headers = {
                "Authorization": f"OAuth {token_record.access_token}",
                "Content-Type": "application/json"
            }
            
            # Ensure path starts with /
            if not folder_path.startswith('/'):
                folder_path = f"/{folder_path}"
            
            params = {"path": folder_path}
            timeout = httpx.Timeout(30.0)
            
            async with httpx.AsyncClient(timeout=timeout) as client:
                # First, check if folder already exists
                check_response = await client.get(
                    f"{self.api_base_url}/resources",
                    params=params,
                    headers=headers
                )
                
                if check_response.status_code == 200:
                    return {"success": True, "folder_path": folder_path, "already_exists": True}
                
                # Try to create the folder
                response = await client.put(
                    f"{self.api_base_url}/resources",
                    params=params,
                    headers=headers
                )
                
                if response.status_code == 201:
                    return {"success": True, "folder_path": folder_path}
                elif response.status_code == 409:
                    return {"success": True, "folder_path": folder_path, "already_exists": True}
                elif response.status_code == 403:
                    try:
                        error_data = response.json()
                        error_detail = error_data.get("description", "Unknown 403 error")
                    except:
                        error_detail = response.text
                    
                    error_msg = f"Permission denied (403): {error_detail}"
                    logger.error(f"Folder creation failed for user {user_id}: {error_msg}")
                    self._record_error(token_record, error_msg, db)
                    return {"success": False, "error": error_msg}
                else:
                    error_msg = f"Failed to create folder: {response.status_code} - {response.text}"
                    logger.error(f"Folder creation failed for user {user_id}: {error_msg}")
                    self._record_error(token_record, error_msg, db)
                    return {"success": False, "error": error_msg}
                    
        except Exception as e:
            error_msg = f"Folder creation failed: {e}"
            logger.error(f"Folder creation exception for user {user_id}: {error_msg}")
            self._record_error(token_record, error_msg, db)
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
        create_date_folders: bool = False
    ) -> str:
        """
        Generate standardized path for video file on Yandex Disk
        
        Args:
            token_record: Token record with folder configuration
            filename: Video filename
            create_date_folders: Ignored - always use single folder
            
        Returns:
            Full path for file on Yandex Disk
        """
        base_path = token_record.full_folder_path
        return f"{base_path}/{filename}"


# Global service instance
yandex_disk_service = YandexDiskService()