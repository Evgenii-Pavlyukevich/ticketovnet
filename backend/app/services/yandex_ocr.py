import base64
import json
import httpx
from typing import Dict, Any, Optional
import logging
from pathlib import Path
import time

from ..core.config import settings

logger = logging.getLogger(__name__)


class YandexOCRService:
    """Yandex Cloud OCR service for extracting text from images using IAM tokens"""
    
    def __init__(self):
        self.base_url = "https://ocr.api.cloud.yandex.net/ocr/v1"
        self.metadata_url = "http://169.254.169.254/computeMetadata/v1/instance/service-accounts/default/token"
        self._cached_token = None
        self._token_expires_at = 0
        
        # Always configured when running on Yandex Cloud VM with service account
        self.configured = True
        logger.info("Yandex OCR service initialized with IAM token authentication")
    
    async def _get_iam_token(self) -> str:
        """Get IAM token from metadata service (cached for efficiency)"""
        current_time = time.time()
        
        # Use cached token if it's still valid (refresh 5 minutes before expiry)
        if self._cached_token and current_time < (self._token_expires_at - 300):
            return self._cached_token
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    self.metadata_url,
                    headers={"Metadata-Flavor": "Google"}
                )
                
                if response.status_code != 200:
                    raise Exception(f"Failed to get IAM token: {response.status_code} - {response.text}")
                
                token_data = response.json()
                access_token = token_data["access_token"]
                expires_in = token_data["expires_in"]
                
                # Cache the token
                self._cached_token = access_token
                self._token_expires_at = current_time + expires_in
                
                logger.info(f"Retrieved new IAM token, expires in {expires_in} seconds")
                return access_token
                
        except Exception as e:
            logger.error(f"Failed to retrieve IAM token: {e}")
            raise Exception(f"IAM token retrieval failed: {e}")
    
    async def _get_headers(self) -> Dict[str, str]:
        """Get authentication headers for Yandex OCR API using IAM token"""
        iam_token = await self._get_iam_token()
        return {
            "Authorization": f"Bearer {iam_token}",
            "Content-Type": "application/json",
            "x-data-logging-enabled": "true"
        }
    
    def _encode_image_to_base64(self, image_path: str) -> str:
        """Encode image file to base64"""
        with open(image_path, "rb") as image_file:
            encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
        return encoded_string
    
    def _encode_image_bytes_to_base64(self, image_bytes: bytes) -> str:
        """Encode image bytes to base64"""
        return base64.b64encode(image_bytes).decode('utf-8')
    
    def _determine_mime_type(self, image_path: str) -> str:
        """Determine MIME type from file extension"""
        extension = Path(image_path).suffix.lower()
        mime_types = {
            '.jpg': 'JPEG',
            '.jpeg': 'JPEG', 
            '.png': 'PNG',
            '.pdf': 'PDF'
        }
        return mime_types.get(extension, 'JPEG')  # Default to JPEG
    
    def _extract_text_from_response(self, response_data: Dict) -> str:
        """Extract full text from Yandex OCR API response"""
        try:
            result = response_data.get("result", {})
            text_annotation = result.get("textAnnotation", {})
            full_text = text_annotation.get("fullText", "")
            return full_text.strip()
        except Exception as e:
            logger.error(f"Error extracting text from OCR response: {e}")
            return ""
    
    def _calculate_confidence(self, response_data: Dict) -> Dict[str, float]:
        """Calculate confidence statistics from OCR response"""
        try:
            # Yandex OCR doesn't provide explicit confidence scores
            # We'll estimate based on the presence of recognized blocks
            result = response_data.get("result", {})
            text_annotation = result.get("textAnnotation", {})
            blocks = text_annotation.get("blocks", [])
            
            if not blocks:
                return {"average": 0, "min": 0, "max": 0}
            
            # Estimate confidence based on number of recognized blocks and text length
            full_text = text_annotation.get("fullText", "")
            text_length = len(full_text.strip())
            
            if text_length == 0:
                confidence = 0
            elif text_length < 10:
                confidence = 60  # Low confidence for very short text
            elif text_length < 50:
                confidence = 80  # Medium confidence
            else:
                confidence = 95  # High confidence for longer text
            
            return {
                "average": confidence,
                "min": confidence,
                "max": confidence
            }
            
        except Exception as e:
            logger.error(f"Error calculating confidence: {e}")
            return {"average": 0, "min": 0, "max": 0}
    
    async def extract_text_from_image(
        self, 
        image_path: str, 
        preprocessing: bool = True
    ) -> Dict[str, Any]:
        """
        Extract text from image using Yandex Cloud OCR
        
        Args:
            image_path: Path to the image file
            preprocessing: Ignored for cloud OCR (kept for interface compatibility)
            
        Returns:
            Dictionary containing extracted text and metadata
        """
        if not self.configured:
            return {
                "success": False,
                "error": "Yandex OCR service is not configured - API key or folder ID missing",
                "extracted_text": "",
                "raw_text": "",
                "confidence": {"average": 0, "min": 0, "max": 0},
                "metadata": {}
            }
        
        if not Path(image_path).exists():
            raise FileNotFoundError(f"Image file not found: {image_path}")
        
        try:
            logger.info(f"Processing image with Yandex OCR: {image_path}")
            
            # Encode image to base64
            image_base64 = self._encode_image_to_base64(image_path)
            mime_type = self._determine_mime_type(image_path)
            
            # Prepare request payload
            payload = {
                "mimeType": mime_type,
                "languageCodes": ["ru", "en"],  # Russian and English
                "model": "page",  # Use page model for document text
                "content": image_base64
            }
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                logger.info("Sending request to Yandex OCR API")
                
                response = await client.post(
                    f"{self.base_url}/recognizeText",
                    headers=await self._get_headers(),
                    json=payload
                )
                
                if response.status_code != 200:
                    error_msg = f"Yandex OCR API error: {response.status_code} - {response.text}"
                    logger.error(error_msg)
                    raise Exception(error_msg)
                
                response_data = response.json()
                logger.info("Received response from Yandex OCR API")
                
                # Extract text from response
                extracted_text = self._extract_text_from_response(response_data)
                
                if not extracted_text:
                    logger.warning("No text extracted from image")
                
                # Calculate confidence statistics
                confidence_stats = self._calculate_confidence(response_data)
                
                # Get image metadata
                image_path_obj = Path(image_path)
                
                result = {
                    "success": True,
                    "extracted_text": extracted_text,
                    "raw_text": extracted_text,  # Same as extracted for cloud OCR
                    "confidence": confidence_stats,
                    "metadata": {
                        "service": "yandex_ocr",
                        "mime_type": mime_type,
                        "file_size": image_path_obj.stat().st_size,
                        "languages": ["ru", "en"],
                        "model": "page"
                    }
                }
                
                logger.info(f"OCR completed. Confidence: {confidence_stats['average']:.1f}%, Text length: {len(extracted_text)}")
                return result
                
        except httpx.TimeoutException:
            logger.error("Yandex OCR API request timed out")
            raise Exception("Yandex OCR API request timed out")
        except httpx.RequestError as e:
            logger.error(f"Yandex OCR API request error: {e}")
            raise Exception(f"Failed to connect to Yandex OCR API: {e}")
        except Exception as e:
            logger.error(f"Unexpected error in Yandex OCR service: {e}")
            return {
                "success": False,
                "error": str(e),
                "extracted_text": "",
                "raw_text": "",
                "confidence": {"average": 0, "min": 0, "max": 0},
                "metadata": {}
            }
    
    async def extract_text_from_bytes(
        self, 
        image_bytes: bytes, 
        filename: str = "uploaded_image",
        mime_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Extract text from image bytes using Yandex Cloud OCR
        
        Args:
            image_bytes: Image file bytes
            filename: Original filename (for logging and mime type detection)
            mime_type: Optional explicit MIME type
            
        Returns:
            Dictionary containing extracted text and metadata
        """
        if not self.configured:
            return {
                "success": False,
                "error": "Yandex OCR service is not configured - API key or folder ID missing",
                "extracted_text": "",
                "raw_text": "",
                "confidence": {"average": 0, "min": 0, "max": 0},
                "metadata": {}
            }
        
        try:
            logger.info(f"Processing uploaded image with Yandex OCR: {filename}")
            
            # Encode image bytes to base64
            image_base64 = self._encode_image_bytes_to_base64(image_bytes)
            
            # Determine MIME type
            if not mime_type:
                # Try to determine from filename
                extension = Path(filename).suffix.lower()
                mime_types = {
                    '.jpg': 'JPEG',
                    '.jpeg': 'JPEG', 
                    '.png': 'PNG',
                    '.pdf': 'PDF'
                }
                mime_type = mime_types.get(extension, 'JPEG')
            
            # Prepare request payload
            payload = {
                "mimeType": mime_type,
                "languageCodes": ["ru", "en"],  # Russian and English
                "model": "page",  # Use page model for document text
                "content": image_base64
            }
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                logger.info("Sending request to Yandex OCR API")
                
                response = await client.post(
                    f"{self.base_url}/recognizeText",
                    headers=await self._get_headers(),
                    json=payload
                )
                
                if response.status_code != 200:
                    error_msg = f"Yandex OCR API error: {response.status_code} - {response.text}"
                    logger.error(error_msg)
                    raise Exception(error_msg)
                
                response_data = response.json()
                logger.info("Received response from Yandex OCR API")
                
                # Extract text from response
                extracted_text = self._extract_text_from_response(response_data)
                
                if not extracted_text:
                    logger.warning("No text extracted from image")
                
                # Calculate confidence statistics
                confidence_stats = self._calculate_confidence(response_data)
                
                result = {
                    "success": True,
                    "extracted_text": extracted_text,
                    "raw_text": extracted_text,  # Same as extracted for cloud OCR
                    "confidence": confidence_stats,
                    "metadata": {
                        "service": "yandex_ocr",
                        "mime_type": mime_type,
                        "file_size": len(image_bytes),
                        "languages": ["ru", "en"],
                        "model": "page",
                        "filename": filename
                    }
                }
                
                logger.info(f"OCR completed. Confidence: {confidence_stats['average']:.1f}%, Text length: {len(extracted_text)}")
                return result
                
        except httpx.TimeoutException:
            logger.error("Yandex OCR API request timed out")
            raise Exception("Yandex OCR API request timed out")
        except httpx.RequestError as e:
            logger.error(f"Yandex OCR API request error: {e}")
            raise Exception(f"Failed to connect to Yandex OCR API: {e}")
        except Exception as e:
            logger.error(f"Unexpected error in Yandex OCR service: {e}")
            return {
                "success": False,
                "error": str(e),
                "extracted_text": "",
                "raw_text": "",
                "confidence": {"average": 0, "min": 0, "max": 0},
                "metadata": {}
            }
    
    def get_supported_formats(self) -> list:
        """Get list of supported image formats"""
        return ['.png', '.jpg', '.jpeg', '.pdf']
    
    def validate_image_format(self, filename: str) -> bool:
        """Validate if image format is supported"""
        if not self.configured:
            return False
        ext = Path(filename).suffix.lower()
        return ext in self.get_supported_formats()


# Global service instance
yandex_ocr_service = YandexOCRService()