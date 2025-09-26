import os
import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from .celery_app import celery_app
from ..core.database import SessionLocal
from ..models.task import Task, TaskStatus
from ..models.subtask import Subtask, SubtaskStatus
from ..models.event import Event
from ..models.user import User
from ..models.camera import Camera
from ..models.yandex_disk_token import YandexDiskToken
from ..services.yandex_gpt import yandex_gpt_service
from ..services.ocr import ocr_service
from ..services.event_pairing import event_pairing_service
from .video_processing import process_single_video

logger = logging.getLogger(__name__)


def get_db_session():
    """Get database session for Celery tasks"""
    return SessionLocal()


@celery_app.task(bind=True, name="process_event_extraction")
def process_event_extraction(self, task_id: int, input_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Process event extraction from text or image
    
    Args:
        task_id: Database task ID
        input_data: Dictionary containing input text or image path
        
    Returns:
        Dictionary with extraction results
    """
    db = get_db_session()
    
    try:
        # Get task from database
        task = db.query(Task).filter(Task.id == task_id).first()
        if not task:
            raise Exception(f"Task {task_id} not found")
        
        logger.info(f"Processing event extraction for task {task_id}")
        
        # Update task status
        task.status = TaskStatus.PROCESSING_EVENTS
        task.processing_started_at = datetime.utcnow().isoformat()
        db.commit()
        
        # Extract text based on task type
        if task.task_type.value == "image_ocr":
            # Process image(s) with OCR
            if not task.input_file_path:
                raise Exception("No image file path specified for OCR processing")
            
            # Handle multiple files (comma-separated) or single file for backward compatibility
            file_paths = [path.strip() for path in task.input_file_path.split(",")]
            
            logger.info(f"Processing {len(file_paths)} image file(s)")
            
            # Verify all files exist
            for file_path in file_paths:
                logger.info(f"Looking for image file at: {file_path}")
                
                if not os.path.exists(file_path):
                    # Log directory contents for debugging
                    parent_dir = os.path.dirname(file_path)
                    if os.path.exists(parent_dir):
                        files_in_dir = os.listdir(parent_dir)
                        logger.error(f"Image file not found at {file_path}")
                        logger.error(f"Files in {parent_dir}: {files_in_dir}")
                    else:
                        logger.error(f"Parent directory {parent_dir} does not exist")
                    
                    raise Exception(f"Image file not found for OCR processing: {file_path}")
            
            # Process single or multiple images
            if len(file_paths) == 1:
                # Single file - use existing method for backward compatibility
                logger.info(f"Processing single image file: {file_paths[0]}")
                ocr_result = asyncio.run(ocr_service.extract_text_from_image(file_paths[0]))
            else:
                # Multiple files - use new method
                logger.info(f"Processing multiple image files: {file_paths}")
                ocr_result = asyncio.run(ocr_service.extract_text_from_multiple_images(file_paths))
            
            if not ocr_result["success"]:
                raise Exception(f"OCR failed: {ocr_result.get('error', 'Unknown error')}")
            
            extracted_text = ocr_result["extracted_text"]
            task.raw_input_text = extracted_text
            
            logger.info(f"OCR extracted {len(extracted_text)} characters")
            
        else:
            # Use existing text input
            extracted_text = task.raw_input_text
        
        if not extracted_text or not extracted_text.strip():
            raise Exception("No text available for event extraction")
        
        # Extract events using YandexGPT
        gpt_result = asyncio.run(yandex_gpt_service.extract_events_from_text(extracted_text))
        
        if not gpt_result["success"]:
            raise Exception("YandexGPT event extraction failed")
        
        events_data = gpt_result["events"]
        task.yandex_gpt_response_raw = gpt_result["raw_response"]
        task.total_events_found = len(events_data)
        
        # Apply event pairing logic for client service events
        logger.info(f"Applying event pairing logic to {len(events_data)} events")
        pairing_result = event_pairing_service.pair_client_service_events(events_data)
        
        # Create Event records for individual events (both paired and unpaired)
        all_events = (pairing_result["unpaired_client_events"] + 
                      pairing_result["general_events"] +
                      # Extract individual events from paired sessions for database storage
                      [session["start_event"] for session in pairing_result["paired_sessions"]] +
                      [session["end_event"] for session in pairing_result["paired_sessions"]])
        
        # Store mapping of event data to database events for pairing relationships
        event_id_mapping = {}
        
        for event_data in all_events:
            # Calculate video time range for individual events
            time_range = yandex_gpt_service.calculate_video_time_range(event_data["time"])
            
            event = Event(
                task_id=task.id,
                event_date=event_data["date"],
                event_time=event_data["time"],
                description=event_data["description"],
                event_category=event_data.get("event_category", "general"),
                extracted_order=event_data["extracted_order"],
                video_start_time=time_range["start_time"],
                video_end_time=time_range["end_time"],
                is_selected=False  # User will select later
            )
            db.add(event)
            db.flush()  # Get the database ID
            
            # Map original event data to database event for pairing
            event_key = f"{event_data['date']}_{event_data['time']}_{event_data['description'][:50]}"
            event_id_mapping[event_key] = event
        
        # Create pairing relationships for client service events
        for session in pairing_result["paired_sessions"]:
            start_key = f"{session['start_event']['date']}_{session['start_event']['time']}_{session['start_event']['description'][:50]}"
            end_key = f"{session['end_event']['date']}_{session['end_event']['time']}_{session['end_event']['description'][:50]}"
            
            if start_key in event_id_mapping and end_key in event_id_mapping:
                start_event = event_id_mapping[start_key]
                end_event = event_id_mapping[end_key]
                
                # Create bi-directional pairing relationship
                end_event.paired_with_event_id = start_event.id
                logger.info(f"Paired client service events: {start_event.id} -> {end_event.id}")
        
        logger.info(f"Created {len(all_events)} events with {len(pairing_result['paired_sessions'])} paired sessions")
        
        # Update task status to indicate successful event extraction
        task.status = TaskStatus.PENDING  # Events found, waiting for user selection
        db.commit()
        
        logger.info(f"Successfully extracted {len(events_data)} events for task {task_id}")
        
        return {
            "success": True,
            "task_id": task_id,
            "events_extracted": len(events_data),
            "events": [
                {
                    "date": event["date"],
                    "time": event["time"],
                    "description": event["description"],
                    "extracted_order": event["extracted_order"]
                }
                for event in events_data
            ]
        }
        
    except Exception as e:
        logger.error(f"Event extraction failed for task {task_id}: {e}")
        
        # Update task with error status
        if 'task' in locals():
            task.status = TaskStatus.FAILED
            task.error_message = str(e)
            db.commit()
        
        raise self.retry(exc=e, countdown=60, max_retries=2)
    
    finally:
        # Always close DB connection
        try:
            db.close()
        except Exception:
            pass  # Ignore errors when closing DB


@celery_app.task(bind=True, name="process_video_task")
def process_video_task(self, task_id: int, selected_event_ids: List[int]) -> Dict[str, Any]:
    """
    Process video extraction for selected events
    
    Args:
        task_id: Database task ID
        selected_event_ids: List of selected event IDs
        
    Returns:
        Dictionary with processing results
    """
    db = get_db_session()
    
    try:
        # Get task and user
        task = db.query(Task).filter(Task.id == task_id).first()
        if not task:
            raise Exception(f"Task {task_id} not found")
        
        user = db.query(User).filter(User.id == task.user_id).first()
        if not user:
            raise Exception(f"User not found for task {task_id}")
        
        logger.info(f"Processing video task {task_id} with {len(selected_event_ids)} events")
        
        # Get user's Yandex Disk token for folder management
        yandex_token = db.query(YandexDiskToken).filter(YandexDiskToken.user_id == user.id).first()
        request_folder_name = None
        if yandex_token:
            request_folder_name = yandex_token.get_next_request_folder_name()
            logger.info(f"Created request folder: {request_folder_name}")
        
        # Get selected events and analyze pairing
        selected_events = db.query(Event).filter(Event.id.in_(selected_event_ids)).all()
        
        # Group events by pairing relationships
        paired_sessions = []
        individual_events = []
        processed_event_ids = set()
        
        for event in selected_events:
            if event.id in processed_event_ids:
                continue
                
            event.is_selected = True
            
            # Check if this is a client service event that's part of a pair
            if (event.event_category == "client_service" and 
                event.paired_with_event_id and 
                event.paired_with_event_id in selected_event_ids):
                
                # This is a paired end event - get the start event
                start_event = db.query(Event).filter(Event.id == event.paired_with_event_id).first()
                if start_event and start_event.id in selected_event_ids:
                    start_event.is_selected = True
                    paired_sessions.append({
                        "start_event": start_event,
                        "end_event": event,
                        "session_type": "client_service"
                    })
                    processed_event_ids.add(start_event.id)
                    processed_event_ids.add(event.id)
                    logger.info(f"Found paired client service events: {start_event.id} -> {event.id}")
                    continue
            
            # Check if this is a start event with a selected paired event
            paired_end_event = None
            if event.event_category == "client_service":
                # Look for end event that pairs with this start event
                paired_end_event = db.query(Event).filter(
                    Event.paired_with_event_id == event.id,
                    Event.id.in_(selected_event_ids)
                ).first()
            
            if paired_end_event:
                paired_end_event.is_selected = True
                paired_sessions.append({
                    "start_event": event,
                    "end_event": paired_end_event,
                    "session_type": "client_service"
                })
                processed_event_ids.add(event.id)
                processed_event_ids.add(paired_end_event.id)
                logger.info(f"Found paired client service events: {event.id} -> {paired_end_event.id}")
            else:
                # Individual event (not paired or general event)
                individual_events.append(event)
                processed_event_ids.add(event.id)
        
        # Calculate total subtasks needed
        total_subtasks = len(paired_sessions) + len(individual_events)
        
        # Update task status
        task.status = TaskStatus.QUEUED
        task.total_events_selected = len(selected_event_ids)
        task.total_subtasks = total_subtasks
        db.commit()
        
        # Get first available camera for the user (TODO: implement camera selection logic)
        camera = db.query(Camera).filter(Camera.user_id == user.id).first()
        if not camera:
            raise Exception("No cameras configured for user")
        
        # Create subtasks
        subtasks = []
        
        # Create paired subtasks for client service interactions
        for session in paired_sessions:
            import uuid
            session_id = str(uuid.uuid4())
            
            # Create subtask covering the full interaction timespan
            subtask = Subtask(
                task_id=task.id,
                event_id=session["start_event"].id,  # Link to start event
                camera_id=camera.id,
                video_date=session["start_event"].event_date,
                video_start_time=session["start_event"].video_start_time,
                video_end_time=session["end_event"].video_end_time,
                status=SubtaskStatus.PENDING,
                # Client service specific fields
                is_client_service_video=True,
                interaction_session_id=session_id,
                video_start_source_event_id=session["start_event"].id,
                video_end_source_event_id=session["end_event"].id,
                request_folder_name=request_folder_name,
                celery_task_id=None  # Will be set when individual tasks are created
            )
            db.add(subtask)
            subtasks.append(subtask)
            logger.info(f"Created paired subtask for session {session_id}: {session['start_event'].event_date} {session['start_event'].video_start_time} -> {session['end_event'].video_end_time}")
        
        # Create individual subtasks for non-paired events
        for event in individual_events:
            subtask = Subtask(
                task_id=task.id,
                event_id=event.id,
                camera_id=camera.id,
                video_date=event.event_date,
                video_start_time=event.video_start_time,
                video_end_time=event.video_end_time,
                status=SubtaskStatus.PENDING,
                is_client_service_video=False,
                request_folder_name=request_folder_name,
                celery_task_id=None  # Will be set when individual tasks are created
            )
            db.add(subtask)
            subtasks.append(subtask)
            logger.info(f"Created individual subtask for event {event.id}: {event.event_date} {event.video_start_time}-{event.video_end_time}")
        
        db.commit()
        
        # Queue individual video processing tasks
        for subtask in subtasks:
            celery_task = process_single_video.delay(subtask.id)
            subtask.celery_task_id = celery_task.id
        
        db.commit()
        
        # Update task status
        task.status = TaskStatus.DOWNLOADING_VIDEOS
        db.commit()
        
        logger.info(f"Queued {len(subtasks)} video processing subtasks for task {task_id} ({len(paired_sessions)} paired sessions, {len(individual_events)} individual events)")
        
        return {
            "success": True,
            "task_id": task_id,
            "subtasks_created": len(subtasks),
            "paired_sessions": len(paired_sessions),
            "individual_events": len(individual_events),
            "request_folder": request_folder_name,
            "subtask_ids": [st.id for st in subtasks]
        }
        
    except Exception as e:
        logger.error(f"Video task processing failed for task {task_id}: {e}")
        
        # Update task with error status
        if 'task' in locals():
            task.status = TaskStatus.FAILED
            task.error_message = str(e)
            db.commit()
        
        db.close()
        raise self.retry(exc=e, countdown=300, max_retries=2)
    
    finally:
        db.close()




@celery_app.task(name="upload_to_yandex_disk")
def upload_to_yandex_disk(subtask_id: int, file_path: str) -> Dict[str, Any]:
    """
    Upload video file to user's Yandex Disk
    
    Args:
        subtask_id: Subtask database ID
        file_path: Local file path to upload
        
    Returns:
        Dictionary with upload result
    """
    db = get_db_session()
    
    try:
        subtask = db.query(Subtask).filter(Subtask.id == subtask_id).first()
        if not subtask:
            raise Exception(f"Subtask {subtask_id} not found")
        
        logger.info(f"Uploading file to Yandex Disk for subtask {subtask_id}")
        
        # Update status
        subtask.status = SubtaskStatus.UPLOADING_TO_YANDEX_DISK
        db.commit()
        
        # TODO: Implement Yandex Disk upload
        # This will be implemented with the Yandex Disk service
        
        # For now, simulate upload
        import time
        time.sleep(2)
        
        # Update status
        subtask.status = SubtaskStatus.COMPLETED
        subtask.public_link = f"https://disk.yandex.ru/example/{subtask_id}"
        db.commit()
        
        logger.info(f"File uploaded successfully for subtask {subtask_id}")
        
        return {
            "success": True,
            "subtask_id": subtask_id,
            "public_link": subtask.public_link
        }
        
    except Exception as e:
        logger.error(f"Yandex Disk upload failed for subtask {subtask_id}: {e}")
        
        if 'subtask' in locals():
            subtask.status = SubtaskStatus.FAILED
            subtask.error_message = f"Upload failed: {str(e)}"
            db.commit()
        
        db.close()
        raise
    
    finally:
        db.close()


@celery_app.task(name="cleanup_expired_tasks")
def cleanup_expired_tasks() -> Dict[str, Any]:
    """Clean up expired tasks and temporary files"""
    db = get_db_session()
    
    try:
        # Clean up tasks older than 7 days
        cutoff_date = datetime.utcnow() - timedelta(days=7)
        
        expired_tasks = db.query(Task).filter(
            Task.created_at < cutoff_date.isoformat(),
            Task.status.in_([TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED])
        ).all()
        
        cleaned_count = 0
        for task in expired_tasks:
            # TODO: Clean up associated files
            db.delete(task)
            cleaned_count += 1
        
        db.commit()
        
        logger.info(f"Cleaned up {cleaned_count} expired tasks")
        
        return {
            "success": True,
            "cleaned_tasks": cleaned_count
        }
        
    except Exception as e:
        logger.error(f"Task cleanup failed: {e}")
        return {"success": False, "error": str(e)}
    
    finally:
        db.close()


@celery_app.task(name="cleanup_temp_files")
def cleanup_temp_files() -> Dict[str, Any]:
    """Clean up temporary files"""
    try:
        import tempfile
        import shutil
        
        temp_dir = tempfile.gettempdir()
        cleaned_files = 0
        
        # TODO: Implement temporary file cleanup logic
        # This should clean up old video files, OCR temp files, etc.
        
        logger.info(f"Cleaned up {cleaned_files} temporary files")
        
        return {
            "success": True,
            "cleaned_files": cleaned_files
        }
        
    except Exception as e:
        logger.error(f"Temp file cleanup failed: {e}")
        return {"success": False, "error": str(e)}