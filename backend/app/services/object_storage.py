import os
import logging
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import boto3
from botocore.exceptions import ClientError, NoCredentialsError
import tempfile

from ..core.config import settings

logger = logging.getLogger(__name__)


class YandexObjectStorageService:
    """Yandex Object Storage (S3-compatible) service for temporary file handling"""
    
    def __init__(self):
        self.access_key = settings.YANDEX_OBJECT_STORAGE_ACCESS_KEY
        self.secret_key = settings.YANDEX_OBJECT_STORAGE_SECRET_KEY
        self.bucket_name = settings.YANDEX_OBJECT_STORAGE_BUCKET
        self.region = settings.YANDEX_OBJECT_STORAGE_REGION
        self.endpoint = settings.YANDEX_OBJECT_STORAGE_ENDPOINT
        
        if not all([self.access_key, self.secret_key, self.bucket_name]):
            logger.warning("Yandex Object Storage credentials not fully configured")
        
        # Initialize S3 client
        self._client = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize S3-compatible client for Yandex Object Storage"""
        try:
            self._client = boto3.client(
                's3',
                endpoint_url=self.endpoint,
                aws_access_key_id=self.access_key,
                aws_secret_access_key=self.secret_key,
                region_name=self.region
            )
            
            # Test connection
            self._client.head_bucket(Bucket=self.bucket_name)
            logger.info(f"Successfully connected to Yandex Object Storage bucket: {self.bucket_name}")
            
        except NoCredentialsError:
            logger.error("Yandex Object Storage credentials not found")
            self._client = None
        except ClientError as e:
            if e.response['Error']['Code'] == '404':
                logger.error(f"Bucket {self.bucket_name} not found")
            else:
                logger.error(f"Failed to connect to Yandex Object Storage: {e}")
            self._client = None
        except Exception as e:
            logger.error(f"Unexpected error initializing Object Storage client: {e}")
            self._client = None
    
    def is_available(self) -> bool:
        """Check if Object Storage is available and configured"""
        return self._client is not None
    
    async def upload_file(
        self, 
        local_file_path: str, 
        object_key: str,
        content_type: Optional[str] = None,
        metadata: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Upload file to Object Storage
        
        Args:
            local_file_path: Path to local file
            object_key: S3 object key (path in bucket)
            content_type: MIME type of file
            metadata: Additional metadata
            
        Returns:
            Dictionary with upload result
        """
        if not self.is_available():
            raise Exception("Object Storage not available")
        
        if not os.path.exists(local_file_path):
            raise FileNotFoundError(f"Local file not found: {local_file_path}")
        
        try:
            file_size = os.path.getsize(local_file_path)
            
            # Prepare upload parameters
            extra_args = {}
            if content_type:
                extra_args['ContentType'] = content_type
            
            if metadata:
                extra_args['Metadata'] = metadata
            
            # Add automatic cleanup metadata
            extra_args['Metadata'] = extra_args.get('Metadata', {})
            extra_args['Metadata']['uploaded_at'] = datetime.utcnow().isoformat()
            extra_args['Metadata']['service'] = 'wb_video_cutter'
            
            logger.info(f"Uploading file to Object Storage: {object_key} ({file_size} bytes)")
            
            # Upload file
            self._client.upload_file(
                local_file_path,
                self.bucket_name,
                object_key,
                ExtraArgs=extra_args
            )
            
            # Generate object URL
            object_url = f"{self.endpoint}/{self.bucket_name}/{object_key}"
            
            logger.info(f"Successfully uploaded file: {object_key}")
            
            return {
                "success": True,
                "object_key": object_key,
                "object_url": object_url,
                "file_size": file_size,
                "bucket": self.bucket_name
            }
            
        except ClientError as e:
            error_msg = f"Upload failed: {e}"
            logger.error(error_msg)
            return {
                "success": False,
                "error": error_msg
            }
        except Exception as e:
            error_msg = f"Unexpected upload error: {e}"
            logger.error(error_msg)
            return {
                "success": False,
                "error": error_msg
            }
    
    async def download_file(
        self, 
        object_key: str, 
        local_file_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Download file from Object Storage
        
        Args:
            object_key: S3 object key
            local_file_path: Local path to save file (optional, will create temp file if not provided)
            
        Returns:
            Dictionary with download result
        """
        if not self.is_available():
            raise Exception("Object Storage not available")
        
        try:
            # Create local file path if not provided
            if not local_file_path:
                temp_file = tempfile.NamedTemporaryFile(delete=False)
                local_file_path = temp_file.name
                temp_file.close()
            
            logger.info(f"Downloading file from Object Storage: {object_key}")
            
            # Download file
            self._client.download_file(
                self.bucket_name,
                object_key,
                local_file_path
            )
            
            file_size = os.path.getsize(local_file_path)
            
            logger.info(f"Successfully downloaded file: {object_key} ({file_size} bytes)")
            
            return {
                "success": True,
                "local_file_path": local_file_path,
                "object_key": object_key,
                "file_size": file_size
            }
            
        except ClientError as e:
            error_msg = f"Download failed: {e}"
            logger.error(error_msg)
            return {
                "success": False,
                "error": error_msg
            }
        except Exception as e:
            error_msg = f"Unexpected download error: {e}"
            logger.error(error_msg)
            return {
                "success": False,
                "error": error_msg
            }
    
    async def delete_file(self, object_key: str) -> Dict[str, Any]:
        """
        Delete file from Object Storage
        
        Args:
            object_key: S3 object key to delete
            
        Returns:
            Dictionary with deletion result
        """
        if not self.is_available():
            raise Exception("Object Storage not available")
        
        try:
            logger.info(f"Deleting file from Object Storage: {object_key}")
            
            self._client.delete_object(
                Bucket=self.bucket_name,
                Key=object_key
            )
            
            logger.info(f"Successfully deleted file: {object_key}")
            
            return {
                "success": True,
                "object_key": object_key,
                "deleted": True
            }
            
        except ClientError as e:
            error_msg = f"Delete failed: {e}"
            logger.error(error_msg)
            return {
                "success": False,
                "error": error_msg
            }
        except Exception as e:
            error_msg = f"Unexpected delete error: {e}"
            logger.error(error_msg)
            return {
                "success": False,
                "error": error_msg
            }
    
    async def list_files(self, prefix: str = "", limit: int = 100) -> Dict[str, Any]:
        """
        List files in Object Storage
        
        Args:
            prefix: Key prefix to filter files
            limit: Maximum number of files to return
            
        Returns:
            Dictionary with file list
        """
        if not self.is_available():
            raise Exception("Object Storage not available")
        
        try:
            logger.info(f"Listing files with prefix: {prefix}")
            
            response = self._client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=prefix,
                MaxKeys=limit
            )
            
            files = []
            if 'Contents' in response:
                for obj in response['Contents']:
                    files.append({
                        "key": obj['Key'],
                        "size": obj['Size'],
                        "last_modified": obj['LastModified'].isoformat(),
                        "etag": obj['ETag'].strip('"')
                    })
            
            logger.info(f"Found {len(files)} files")
            
            return {
                "success": True,
                "files": files,
                "count": len(files),
                "truncated": response.get('IsTruncated', False)
            }
            
        except ClientError as e:
            error_msg = f"List failed: {e}"
            logger.error(error_msg)
            return {
                "success": False,
                "error": error_msg
            }
        except Exception as e:
            error_msg = f"Unexpected list error: {e}"
            logger.error(error_msg)
            return {
                "success": False,
                "error": error_msg
            }
    
    async def cleanup_expired_files(self, max_age_days: int = 7) -> Dict[str, Any]:
        """
        Clean up files older than specified age
        
        Args:
            max_age_days: Maximum age of files in days
            
        Returns:
            Dictionary with cleanup results
        """
        if not self.is_available():
            raise Exception("Object Storage not available")
        
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=max_age_days)
            
            # List all files
            list_result = await self.list_files(limit=1000)
            if not list_result["success"]:
                return list_result
            
            expired_files = []
            for file_info in list_result["files"]:
                file_date = datetime.fromisoformat(file_info["last_modified"].replace('Z', '+00:00'))
                if file_date.replace(tzinfo=None) < cutoff_date:
                    expired_files.append(file_info["key"])
            
            # Delete expired files
            deleted_count = 0
            for object_key in expired_files:
                delete_result = await self.delete_file(object_key)
                if delete_result["success"]:
                    deleted_count += 1
            
            logger.info(f"Cleaned up {deleted_count} expired files")
            
            return {
                "success": True,
                "deleted_count": deleted_count,
                "total_expired": len(expired_files)
            }
            
        except Exception as e:
            error_msg = f"Cleanup failed: {e}"
            logger.error(error_msg)
            return {
                "success": False,
                "error": error_msg
            }
    
    def generate_object_key(
        self, 
        user_id: int, 
        subtask_id: int, 
        filename: str,
        file_type: str = "video"
    ) -> str:
        """
        Generate standardized object key for file storage
        
        Args:
            user_id: User ID
            subtask_id: Subtask ID
            filename: Original filename
            file_type: Type of file (video, temp, etc.)
            
        Returns:
            Object key string
        """
        date_prefix = datetime.utcnow().strftime("%Y/%m/%d")
        return f"{file_type}/{date_prefix}/user_{user_id}/subtask_{subtask_id}/{filename}"
    
    def generate_temp_key(self, filename: str, prefix: str = "temp") -> str:
        """Generate temporary file key"""
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        return f"{prefix}/{timestamp}_{filename}"


# Global service instance
object_storage_service = YandexObjectStorageService()