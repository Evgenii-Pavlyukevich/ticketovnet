import os
import asyncio
import logging
from datetime import datetime
from typing import Dict, Any
from sqlalchemy.orm import Session

from .celery_app import celery_app
from ..core.database import SessionLocal
from ..models.subtask import Subtask, SubtaskStatus, SubtaskErrorType
from ..models.task import Task, TaskStatus
from ..services.ipeye_automation import ipeye_automation_service
from ..services.object_storage import object_storage_service
from ..services.yandex_disk import yandex_disk_service


def transliterate_cyrillic_to_ascii(text: str) -> str:
    """
    Convert Cyrillic characters to ASCII-safe equivalents
    Universal transliteration for all Russian letters
    """
    cyrillic_to_latin = {
        'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd',
        'е': 'e', 'ё': 'yo', 'ж': 'zh', 'з': 'z', 'и': 'i',
        'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm', 'н': 'n',
        'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't',
        'у': 'u', 'ф': 'f', 'х': 'kh', 'ц': 'ts', 'ч': 'ch',
        'ш': 'sh', 'щ': 'sch', 'ъ': '', 'ы': 'y', 'ь': '',
        'э': 'e', 'ю': 'yu', 'я': 'ya',
        'А': 'A', 'Б': 'B', 'В': 'V', 'Г': 'G', 'Д': 'D',
        'Е': 'E', 'Ё': 'Yo', 'Ж': 'Zh', 'З': 'Z', 'И': 'I',
        'Й': 'Y', 'К': 'K', 'Л': 'L', 'М': 'M', 'Н': 'N',
        'О': 'O', 'П': 'P', 'Р': 'R', 'С': 'S', 'Т': 'T',
        'У': 'U', 'Ф': 'F', 'Х': 'Kh', 'Ц': 'Ts', 'Ч': 'Ch',
        'Ш': 'Sh', 'Щ': 'Sch', 'Ъ': '', 'Ы': 'Y', 'Ь': '',
        'Э': 'E', 'Ю': 'Yu', 'Я': 'Ya'
    }
    
    result = ""
    for char in text:
        if char in cyrillic_to_latin:
            result += cyrillic_to_latin[char]
        else:
            result += char  # Keep non-Cyrillic characters as-is
    
    return result


logger = logging.getLogger(__name__)


def get_db_session():
    """Get database session for Celery tasks"""
    return SessionLocal()


@celery_app.task(bind=True, name="process_single_video")
def process_single_video(self, subtask_id: int) -> Dict[str, Any]:
    """
    Process a single video extraction subtask with complete pipeline
    
    Args:
        subtask_id: Subtask database ID
        
    Returns:
        Dictionary with processing result
    """
    db = get_db_session()
    
    try:
        # Get subtask with related data
        subtask = db.query(Subtask).filter(Subtask.id == subtask_id).first()
        if not subtask:
            raise Exception(f"Subtask {subtask_id} not found")
        
        logger.info(f"Starting video processing for subtask {subtask_id}")
        
        # Update initial status
        subtask.status = SubtaskStatus.IN_PROGRESS
        subtask.processing_started_at = datetime.utcnow().isoformat()
        db.commit()
        
        # Get camera name for automation
        camera_name = subtask.camera.name
        
        # Step 1: Browser automation - Download video from ipeye.ru
        subtask.status = SubtaskStatus.LOGGING_IN
        db.commit()
        
        # Run async automation in proper context
        download_result = asyncio.run(ipeye_automation_service.download_video_for_event(
            camera_name=camera_name,
            date=subtask.video_date,
            start_time=subtask.video_start_time,
            end_time=subtask.video_end_time
        ))
        
        if not download_result["success"]:
            error_msg = download_result.get("error", "Video download failed")
            logger.error(f"Video download failed for subtask {subtask_id}: {error_msg}")
            
            # Determine error type
            if "login" in error_msg.lower():
                subtask.error_type = SubtaskErrorType.AUTHENTICATION_FAILED
            elif "camera" in error_msg.lower() or "find" in error_msg.lower():
                subtask.error_type = SubtaskErrorType.CAMERA_NOT_FOUND
            elif "download" in error_msg.lower():
                subtask.error_type = SubtaskErrorType.DOWNLOAD_FAILED
            else:
                subtask.error_type = SubtaskErrorType.BROWSER_ERROR
            
            raise Exception(error_msg)
        
        local_video_path = download_result["local_file_path"]
        suggested_filename = download_result["suggested_filename"]
        
        logger.info(f"Video downloaded successfully: {local_video_path}")
        
        # Update filename information
        subtask.original_filename = os.path.basename(local_video_path)
        subtask.processed_filename = suggested_filename
        subtask.local_file_path = local_video_path
        subtask.file_size_bytes = os.path.getsize(local_video_path)
        
        # Step 2: Upload to Object Storage (temporary)
        subtask.status = SubtaskStatus.UPLOADING_TO_STORAGE
        db.commit()
        
        if object_storage_service.is_available():
            logger.info(f"Uploading to Object Storage for subtask {subtask_id}")
            
            object_key = object_storage_service.generate_object_key(
                user_id=subtask.task.user_id,
                subtask_id=subtask.id,
                filename=suggested_filename
            )
            
            # Convert Cyrillic to ASCII-safe for S3 metadata (AWS requirement)
            ascii_camera_name = transliterate_cyrillic_to_ascii(camera_name)
            
            storage_result = asyncio.run(object_storage_service.upload_file(
                local_file_path=local_video_path,
                object_key=object_key,
                content_type="video/mp4",
                metadata={
                    "subtask-id": str(subtask.id),
                    "camera-name": ascii_camera_name,
                    "video-date": subtask.video_date,
                    "processing-type": "wb-video-cutter"
                }
            ))
            
            if storage_result["success"]:
                subtask.object_storage_path = object_key
                logger.info(f"Successfully uploaded to Object Storage: {object_key}")
            else:
                logger.warning(f"Object Storage upload failed: {storage_result.get('error')}")
        
        # Step 3: Upload to User's Yandex Disk
        subtask.status = SubtaskStatus.UPLOADING_TO_YANDEX_DISK
        db.commit()
        
        logger.info(f"Uploading to Yandex Disk for subtask {subtask_id}")
        
        # Get user's Yandex Disk configuration
        user = subtask.task.user
        yandex_disk_token = user.yandex_disk_token
        
        if not yandex_disk_token or not yandex_disk_token.is_valid:
            raise Exception("User's Yandex Disk is not configured or token is invalid")
        
        # Upload to Yandex Disk using request-based folder structure
        upload_result = asyncio.run(yandex_disk_service.upload_file_with_folder_structure(
            user_id=user.id,
            local_file_path=local_video_path,
            subtask=subtask,
            db=db,
            make_public=yandex_disk_token.make_files_public
        ))
        
        if not upload_result["success"]:
            subtask.error_type = SubtaskErrorType.YANDEX_DISK_ERROR
            raise Exception(f"Yandex Disk upload failed: {upload_result.get('error')}")
        
        # Update subtask with results
        subtask.yandex_disk_path = upload_result.get("remote_file_path", upload_result.get("folder_structure", {}).get("full_path"))
        subtask.public_link = upload_result.get("public_url")
        
        # Log folder structure information
        if "folder_structure" in upload_result:
            folder_info = upload_result["folder_structure"]
            logger.info(f"Video uploaded with folder structure - Request: {folder_info['request_folder']}, Client Service: {folder_info['is_client_service']}, Path: {folder_info['full_path']}")
        
        logger.info(f"Successfully uploaded to Yandex Disk: {subtask.yandex_disk_path}")
        
        # Step 4: Cleanup local file
        try:
            os.unlink(local_video_path)
            logger.info(f"Cleaned up local file: {local_video_path}")
        except Exception as e:
            logger.warning(f"Failed to cleanup local file: {e}")
        
        # Step 5: Update completion status
        subtask.status = SubtaskStatus.COMPLETED
        subtask.processing_completed_at = datetime.utcnow().isoformat()
        
        # Calculate processing duration
        if subtask.processing_started_at:
            start_time = datetime.fromisoformat(subtask.processing_started_at)
            duration = (datetime.utcnow() - start_time).total_seconds()
            subtask.download_duration_seconds = int(duration)
        
        # Update parent task progress
        task = subtask.task
        task.subtasks_completed += 1
        
        # Check if all subtasks are completed
        if task.subtasks_completed >= task.total_subtasks:
            task.status = TaskStatus.COMPLETED
            task.processing_completed_at = datetime.utcnow().isoformat()
            logger.info(f"Task {task.id} completed - all subtasks finished")
        else:
            task.status = TaskStatus.DOWNLOADING_VIDEOS  # Keep in progress status
        
        db.commit()
        
        logger.info(f"Video processing completed successfully for subtask {subtask_id}")
        
        return {
            "success": True,
            "subtask_id": subtask_id,
            "local_file_path": local_video_path,
            "yandex_disk_path": yandex_path,
            "public_link": subtask.public_link,
            "file_size": subtask.file_size_bytes,
            "processing_duration": subtask.download_duration_seconds
        }
        
    except Exception as e:
        logger.error(f"Video processing failed for subtask {subtask_id}: {e}")
        
        # Update subtask with error status
        if 'subtask' in locals() and subtask:
            subtask.status = SubtaskStatus.FAILED
            subtask.error_message = str(e)
            subtask.processing_completed_at = datetime.utcnow().isoformat()
            
            # Clean up local file if it exists
            if hasattr(subtask, 'local_file_path') and subtask.local_file_path and os.path.exists(subtask.local_file_path):
                try:
                    os.unlink(subtask.local_file_path)
                except:
                    pass
            
            # Update parent task
            task = subtask.task
            task.subtasks_failed += 1
            
            # Check if we should retry
            if subtask.can_retry and not isinstance(e, (
                Exception,  # Critical errors that shouldn't be retried
            )):
                subtask.retry_count += 1
                subtask.status = SubtaskStatus.RETRYING
                logger.info(f"Retrying subtask {subtask_id} (attempt {subtask.retry_count})")
                
                db.commit()
                db.close()
                
                # Retry with delay
                raise self.retry(exc=e, countdown=300, max_retries=subtask.max_retries)
            else:
                # Check if all subtasks are finished (completed or failed)
                total_finished = task.subtasks_completed + task.subtasks_failed
                if total_finished >= task.total_subtasks:
                    if task.subtasks_completed > 0:
                        task.status = TaskStatus.COMPLETED  # Partial success
                    else:
                        task.status = TaskStatus.FAILED  # Complete failure
                    task.processing_completed_at = datetime.utcnow().isoformat()
            
            db.commit()
        
        db.close()
        return {
            "success": False,
            "subtask_id": subtask_id,
            "error": str(e)
        }
    
    finally:
        db.close()


@celery_app.task(bind=True, name="cleanup_failed_subtask")
def cleanup_failed_subtask(self, subtask_id: int) -> Dict[str, Any]:
    """Clean up resources for failed subtask"""
    db = get_db_session()
    
    try:
        subtask = db.query(Subtask).filter(Subtask.id == subtask_id).first()
        if not subtask:
            return {"success": False, "error": "Subtask not found"}
        
        cleanup_count = 0
        
        # Clean up local file
        if subtask.local_file_path and os.path.exists(subtask.local_file_path):
            try:
                os.unlink(subtask.local_file_path)
                cleanup_count += 1
                logger.info(f"Cleaned up local file: {subtask.local_file_path}")
            except Exception as e:
                logger.warning(f"Failed to cleanup local file: {e}")
        
        # Clean up Object Storage file
        if subtask.object_storage_path and object_storage_service.is_available():
            try:
                result = asyncio.run(object_storage_service.delete_file(subtask.object_storage_path))
                if result["success"]:
                    cleanup_count += 1
                    logger.info(f"Cleaned up Object Storage file: {subtask.object_storage_path}")
            except Exception as e:
                logger.warning(f"Failed to cleanup Object Storage file: {e}")
        
        return {
            "success": True,
            "subtask_id": subtask_id,
            "cleaned_files": cleanup_count
        }
        
    except Exception as e:
        logger.error(f"Cleanup failed for subtask {subtask_id}: {e}")
        return {"success": False, "error": str(e)}
    
    finally:
        db.close()


@celery_app.task(name="monitor_video_processing")
def monitor_video_processing() -> Dict[str, Any]:
    """Monitor and report on video processing status"""
    db = get_db_session()
    
    try:
        # Get statistics
        total_subtasks = db.query(Subtask).count()
        
        pending_subtasks = db.query(Subtask).filter(
            Subtask.status == SubtaskStatus.PENDING
        ).count()
        
        processing_subtasks = db.query(Subtask).filter(
            Subtask.status.in_([
                SubtaskStatus.IN_PROGRESS,
                SubtaskStatus.LOGGING_IN,
                SubtaskStatus.FINDING_CAMERA,
                SubtaskStatus.DOWNLOADING_VIDEO,
                SubtaskStatus.UPLOADING_TO_STORAGE,
                SubtaskStatus.UPLOADING_TO_YANDEX_DISK
            ])
        ).count()
        
        completed_subtasks = db.query(Subtask).filter(
            Subtask.status == SubtaskStatus.COMPLETED
        ).count()
        
        failed_subtasks = db.query(Subtask).filter(
            Subtask.status == SubtaskStatus.FAILED
        ).count()
        
        # Get recent failures for debugging
        recent_failures = db.query(Subtask).filter(
            Subtask.status == SubtaskStatus.FAILED,
            Subtask.processing_completed_at.isnot(None)
        ).order_by(Subtask.processing_completed_at.desc()).limit(5).all()
        
        failure_details = []
        for failure in recent_failures:
            failure_details.append({
                "id": failure.id,
                "error_type": failure.error_type.value if failure.error_type else "unknown",
                "error_message": failure.error_message,
                "camera_name": failure.camera.name if failure.camera else "unknown",
                "failed_at": failure.processing_completed_at
            })
        
        stats = {
            "total_subtasks": total_subtasks,
            "pending": pending_subtasks,
            "processing": processing_subtasks,
            "completed": completed_subtasks,
            "failed": failed_subtasks,
            "success_rate": round((completed_subtasks / max(total_subtasks, 1)) * 100, 2),
            "recent_failures": failure_details,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        logger.info(f"Video processing stats: {stats}")
        return stats
        
    except Exception as e:
        logger.error(f"Monitoring failed: {e}")
        return {"error": str(e), "timestamp": datetime.utcnow().isoformat()}
    
    finally:
        db.close()