import os
import tempfile
import logging
from typing import Optional, Dict, Any
from pathlib import Path
import subprocess

from PIL import Image
import pytesseract

from ..core.config import settings

logger = logging.getLogger(__name__)


class OCRService:
    """Tesseract OCR service for extracting text from images"""
    
    def __init__(self):
        self.tesseract_path = settings.TESSERACT_PATH
        self.language = settings.TESSERACT_LANG
        
        # Configure pytesseract
        if self.tesseract_path:
            pytesseract.pytesseract.tesseract_cmd = self.tesseract_path
        
        # Test tesseract availability - don't crash if not available
        self.available = self._verify_tesseract_installation()
    
    def _verify_tesseract_installation(self) -> bool:
        """Verify that Tesseract is properly installed and configured"""
        try:
            version = pytesseract.get_tesseract_version()
            logger.info(f"Tesseract version: {version}")
            
            # Test languages
            available_langs = pytesseract.get_languages()
            logger.info(f"Available Tesseract languages: {available_langs}")
            
            # Check if required languages are available
            required_langs = self.language.split('+')
            missing_langs = [lang for lang in required_langs if lang not in available_langs]
            
            if missing_langs:
                logger.warning(f"Missing Tesseract languages: {missing_langs}")
                return False
            else:
                logger.info(f"All required languages available: {required_langs}")
                return True
                
        except Exception as e:
            logger.error(f"Tesseract verification failed: {e}")
            logger.warning("OCR service will not be available due to Tesseract configuration issues")
            return False
    
    async def extract_text_from_image(
        self, 
        image_path: str, 
        preprocessing: bool = True
    ) -> Dict[str, Any]:
        """
        Extract text from image using Tesseract OCR
        
        Args:
            image_path: Path to the image file
            preprocessing: Whether to apply image preprocessing
            
        Returns:
            Dictionary containing extracted text and metadata
        """
        if not self.available:
            return {
                "success": False,
                "error": "OCR service is not available - Tesseract is not properly configured",
                "extracted_text": "",
                "raw_text": "",
                "confidence": {"average": 0, "scores": [], "min": 0, "max": 0},
                "metadata": {}
            }
        
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image file not found: {image_path}")
        
        try:
            logger.info(f"Processing image: {image_path}")
            
            # Load and preprocess image
            image = Image.open(image_path)
            
            if preprocessing:
                image = self._preprocess_image(image)
            
            # Configure Tesseract parameters for better accuracy
            custom_config = self._get_tesseract_config()
            
            # Extract text
            extracted_text = pytesseract.image_to_string(
                image, 
                lang=self.language,
                config=custom_config
            )
            
            # Get additional OCR data (confidence, bounding boxes, etc.)
            ocr_data = pytesseract.image_to_data(
                image,
                lang=self.language,
                config=custom_config,
                output_type=pytesseract.Output.DICT
            )
            
            # Calculate confidence statistics
            confidence_scores = [
                int(conf) for conf in ocr_data['conf'] 
                if int(conf) > 0  # Filter out invalid confidence scores
            ]
            
            avg_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0
            
            # Clean extracted text
            cleaned_text = self._clean_extracted_text(extracted_text)
            
            result = {
                "success": True,
                "extracted_text": cleaned_text,
                "raw_text": extracted_text,
                "confidence": {
                    "average": round(avg_confidence, 2),
                    "scores": confidence_scores,
                    "min": min(confidence_scores) if confidence_scores else 0,
                    "max": max(confidence_scores) if confidence_scores else 0
                },
                "metadata": {
                    "language": self.language,
                    "image_size": image.size,
                    "words_detected": len([w for w in ocr_data['text'] if w.strip()]),
                    "preprocessing_applied": preprocessing
                }
            }
            
            logger.info(f"OCR completed. Confidence: {avg_confidence:.2f}%, Text length: {len(cleaned_text)}")
            return result
            
        except Exception as e:
            logger.error(f"OCR extraction failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "extracted_text": "",
                "raw_text": "",
                "confidence": {"average": 0, "scores": [], "min": 0, "max": 0},
                "metadata": {}
            }
    
    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """
        Apply image preprocessing to improve OCR accuracy
        
        Args:
            image: PIL Image object
            
        Returns:
            Preprocessed PIL Image
        """
        try:
            # Convert to RGB if necessary
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            # Convert to grayscale for better OCR
            image = image.convert('L')
            
            # Resize image if it's too small (OCR works better on larger images)
            width, height = image.size
            if width < 1000 or height < 1000:
                scale_factor = max(1000 / width, 1000 / height)
                new_size = (int(width * scale_factor), int(height * scale_factor))
                image = image.resize(new_size, Image.Resampling.LANCZOS)
                logger.debug(f"Resized image to: {new_size}")
            
            # Apply sharpening filter
            from PIL import ImageFilter, ImageEnhance
            
            # Enhance contrast
            enhancer = ImageEnhance.Contrast(image)
            image = enhancer.enhance(1.5)
            
            # Sharpen
            image = image.filter(ImageFilter.SHARPEN)
            
            logger.debug("Applied image preprocessing")
            return image
            
        except Exception as e:
            logger.warning(f"Image preprocessing failed: {e}")
            return image  # Return original image if preprocessing fails
    
    def _get_tesseract_config(self) -> str:
        """Get Tesseract configuration for optimal text extraction"""
        # PSM (Page Segmentation Mode):
        # 6 = Uniform block of text
        # 13 = Raw line. Treat image as single text line
        # OEM (OCR Engine Mode):
        # 3 = Default (both Legacy and LSTM)
        
        config = (
            '--psm 6 '  # Assume uniform block of text
            '--oem 3 '  # Use both Legacy and LSTM OCR engines
            '-c tessedit_char_whitelist=0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyzАБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдеёжзийклмнопрстуфхцчшщъыьэюя.,:-() '
        )
        
        return config
    
    def _clean_extracted_text(self, text: str) -> str:
        """
        Clean and normalize extracted text
        
        Args:
            text: Raw OCR text
            
        Returns:
            Cleaned text
        """
        if not text:
            return ""
        
        # Remove extra whitespace and normalize line breaks
        lines = [line.strip() for line in text.split('\n')]
        lines = [line for line in lines if line]  # Remove empty lines
        
        # Join lines with single spaces
        cleaned = ' '.join(lines)
        
        # Remove multiple consecutive spaces
        import re
        cleaned = re.sub(r'\s+', ' ', cleaned)
        
        return cleaned.strip()
    
    async def extract_text_from_bytes(
        self, 
        image_bytes: bytes, 
        filename: str = "uploaded_image"
    ) -> Dict[str, Any]:
        """
        Extract text from image bytes (for uploaded files)
        
        Args:
            image_bytes: Image file bytes
            filename: Original filename (for logging)
            
        Returns:
            Dictionary containing extracted text and metadata
        """
        try:
            # Create temporary file
            with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as temp_file:
                temp_file.write(image_bytes)
                temp_path = temp_file.name
            
            logger.info(f"Processing uploaded image: {filename}")
            
            # Process the temporary file
            result = await self.extract_text_from_image(temp_path)
            
            # Clean up temporary file
            os.unlink(temp_path)
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to process image bytes: {e}")
            return {
                "success": False,
                "error": str(e),
                "extracted_text": "",
                "raw_text": "",
                "confidence": {"average": 0, "scores": [], "min": 0, "max": 0},
                "metadata": {}
            }
    
    def get_supported_formats(self) -> list:
        """Get list of supported image formats"""
        return ['.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff', '.webp']
    
    def validate_image_format(self, filename: str) -> bool:
        """Validate if image format is supported"""
        if not self.available:
            return False
        ext = Path(filename).suffix.lower()
        return ext in self.get_supported_formats()


class HybridOCRService:
    """Hybrid OCR service that tries Yandex Cloud OCR first, falls back to Tesseract"""
    
    def __init__(self):
        # Import here to avoid circular imports
        from .yandex_ocr import yandex_ocr_service
        
        self.yandex_ocr = yandex_ocr_service
        self.tesseract_ocr = OCRService()
        
        # Service is available if either Yandex OCR is configured or Tesseract is available
        self.available = self.yandex_ocr.configured or self.tesseract_ocr.available
        
        logger.info(f"Hybrid OCR Service initialized:")
        logger.info(f"  - Yandex Cloud OCR: {'✓' if self.yandex_ocr.configured else '✗'}")
        logger.info(f"  - Tesseract OCR: {'✓' if self.tesseract_ocr.available else '✗'}")
    
    async def extract_text_from_image(
        self, 
        image_path: str, 
        preprocessing: bool = True
    ) -> Dict[str, Any]:
        """
        Extract text from image using Yandex Cloud OCR first, Tesseract as fallback
        """
        logger.info(f"Starting hybrid OCR processing for: {image_path}")
        
        # Try Yandex Cloud OCR first
        if self.yandex_ocr.configured:
            try:
                logger.info("Attempting Yandex Cloud OCR...")
                result = await self.yandex_ocr.extract_text_from_image(image_path, preprocessing)
                
                if result["success"] and result["extracted_text"].strip():
                    logger.info(f"Yandex Cloud OCR successful: {len(result['extracted_text'])} chars extracted")
                    return result
                else:
                    logger.warning("Yandex Cloud OCR returned no text, trying Tesseract fallback...")
                    
            except Exception as e:
                logger.error(f"Yandex Cloud OCR failed: {e}")
                logger.info("Falling back to Tesseract OCR...")
        
        # Fallback to Tesseract OCR
        if self.tesseract_ocr.available:
            try:
                logger.info("Using Tesseract OCR fallback...")
                result = await self.tesseract_ocr.extract_text_from_image(image_path, preprocessing)
                
                if result["success"]:
                    # Mark as fallback in metadata
                    result["metadata"]["primary_service"] = "tesseract_fallback"
                    logger.info(f"Tesseract OCR successful: {len(result['extracted_text'])} chars extracted")
                    return result
                    
            except Exception as e:
                logger.error(f"Tesseract OCR also failed: {e}")
        
        # Both services failed
        return {
            "success": False,
            "error": "Both Yandex Cloud OCR and Tesseract OCR failed",
            "extracted_text": "",
            "raw_text": "",
            "confidence": {"average": 0, "scores": [], "min": 0, "max": 0},
            "metadata": {
                "yandex_ocr_configured": self.yandex_ocr.configured,
                "tesseract_available": self.tesseract_ocr.available
            }
        }
    
    async def extract_text_from_bytes(
        self, 
        image_bytes: bytes, 
        filename: str = "uploaded_image"
    ) -> Dict[str, Any]:
        """
        Extract text from image bytes using Yandex Cloud OCR first, Tesseract as fallback
        """
        logger.info(f"Starting hybrid OCR processing for uploaded: {filename}")
        
        # Try Yandex Cloud OCR first
        if self.yandex_ocr.configured:
            try:
                logger.info("Attempting Yandex Cloud OCR...")
                result = await self.yandex_ocr.extract_text_from_bytes(image_bytes, filename)
                
                if result["success"] and result["extracted_text"].strip():
                    logger.info(f"Yandex Cloud OCR successful: {len(result['extracted_text'])} chars extracted")
                    return result
                else:
                    logger.warning("Yandex Cloud OCR returned no text, trying Tesseract fallback...")
                    
            except Exception as e:
                logger.error(f"Yandex Cloud OCR failed: {e}")
                logger.info("Falling back to Tesseract OCR...")
        
        # Fallback to Tesseract OCR
        if self.tesseract_ocr.available:
            try:
                logger.info("Using Tesseract OCR fallback...")
                result = await self.tesseract_ocr.extract_text_from_bytes(image_bytes, filename)
                
                if result["success"]:
                    # Mark as fallback in metadata
                    result["metadata"]["primary_service"] = "tesseract_fallback"
                    logger.info(f"Tesseract OCR successful: {len(result['extracted_text'])} chars extracted")
                    return result
                    
            except Exception as e:
                logger.error(f"Tesseract OCR also failed: {e}")
        
        # Both services failed
        return {
            "success": False,
            "error": "Both Yandex Cloud OCR and Tesseract OCR failed",
            "extracted_text": "",
            "raw_text": "",
            "confidence": {"average": 0, "scores": [], "min": 0, "max": 0},
            "metadata": {
                "yandex_ocr_configured": self.yandex_ocr.configured,
                "tesseract_available": self.tesseract_ocr.available,
                "filename": filename
            }
        }
    
    def get_supported_formats(self) -> list:
        """Get list of supported image formats (union of both services)"""
        yandex_formats = self.yandex_ocr.get_supported_formats() if self.yandex_ocr.configured else []
        tesseract_formats = self.tesseract_ocr.get_supported_formats() if self.tesseract_ocr.available else []
        
        # Return union of both sets
        all_formats = set(yandex_formats + tesseract_formats)
        return list(all_formats)
    
    def validate_image_format(self, filename: str) -> bool:
        """Validate if image format is supported by either service"""
        return (
            (self.yandex_ocr.configured and self.yandex_ocr.validate_image_format(filename)) or
            (self.tesseract_ocr.available and self.tesseract_ocr.validate_image_format(filename))
        )
    
    async def extract_text_from_multiple_images(
        self,
        image_files_data: list[tuple[bytes, str]],  # [(image_bytes, filename), ...]
        preprocessing: bool = True
    ) -> Dict[str, Any]:
        """
        Extract text from multiple images and combine the results
        
        Args:
            image_files_data: List of tuples containing (image_bytes, filename)
            preprocessing: Whether to apply image preprocessing
            
        Returns:
            Dictionary containing combined text and metadata from all images
        """
        if not image_files_data:
            return {
                "success": False,
                "error": "No images provided",
                "extracted_text": "",
                "raw_text": "",
                "confidence": {"average": 0, "scores": [], "min": 0, "max": 0},
                "metadata": {
                    "total_images": 0,
                    "successful_extractions": 0,
                    "failed_extractions": 0
                }
            }
        
        logger.info(f"Starting multi-image OCR processing for {len(image_files_data)} images")
        
        combined_text = ""
        combined_raw_text = ""
        all_confidence_scores = []
        successful_extractions = 0
        failed_extractions = 0
        extraction_details = []
        
        for i, (image_bytes, filename) in enumerate(image_files_data, 1):
            try:
                logger.info(f"Processing image {i}/{len(image_files_data)}: {filename}")
                
                # Extract text from this image
                result = await self.extract_text_from_bytes(image_bytes, filename)
                
                extraction_detail = {
                    "filename": filename,
                    "success": result["success"],
                    "text_length": len(result["extracted_text"]) if result["success"] else 0,
                    "confidence": result.get("confidence", {}).get("average", 0)
                }
                
                if result["success"] and result["extracted_text"].strip():
                    # Add text with source tracking
                    combined_text += f"\n=== Скриншот {i}: {filename} ===\n"
                    combined_text += result["extracted_text"].strip() + "\n"
                    
                    combined_raw_text += f"\n=== RAW Скриншот {i}: {filename} ===\n"
                    combined_raw_text += result["raw_text"] + "\n"
                    
                    # Collect confidence scores
                    confidence_data = result.get("confidence", {})
                    if confidence_data.get("scores"):
                        all_confidence_scores.extend(confidence_data["scores"])
                    
                    successful_extractions += 1
                    logger.info(f"Successfully extracted {len(result['extracted_text'])} characters from {filename}")
                else:
                    failed_extractions += 1
                    extraction_detail["error"] = result.get("error", "Unknown error")
                    logger.warning(f"Failed to extract text from {filename}: {result.get('error', 'Unknown error')}")
                
                extraction_details.append(extraction_detail)
                
            except Exception as e:
                failed_extractions += 1
                error_msg = f"Exception processing {filename}: {str(e)}"
                logger.error(error_msg)
                extraction_details.append({
                    "filename": filename,
                    "success": False,
                    "error": error_msg,
                    "text_length": 0,
                    "confidence": 0
                })
        
        # Calculate overall statistics
        overall_success = successful_extractions > 0
        total_text_length = len(combined_text.strip())
        
        # Calculate overall confidence
        avg_confidence = 0
        if all_confidence_scores:
            avg_confidence = sum(all_confidence_scores) / len(all_confidence_scores)
        
        result = {
            "success": overall_success,
            "extracted_text": combined_text.strip(),
            "raw_text": combined_raw_text.strip(),
            "confidence": {
                "average": round(avg_confidence, 2),
                "scores": all_confidence_scores,
                "min": min(all_confidence_scores) if all_confidence_scores else 0,
                "max": max(all_confidence_scores) if all_confidence_scores else 0
            },
            "metadata": {
                "total_images": len(image_files_data),
                "successful_extractions": successful_extractions,
                "failed_extractions": failed_extractions,
                "total_text_length": total_text_length,
                "extraction_details": extraction_details,
                "multi_image_processing": True
            }
        }
        
        if not overall_success:
            result["error"] = f"Failed to extract text from all {len(image_files_data)} images"
        
        logger.info(f"Multi-image OCR completed: {successful_extractions}/{len(image_files_data)} successful, {total_text_length} total characters")
        return result


# Global service instance - now uses hybrid approach
ocr_service = HybridOCRService()