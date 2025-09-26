import os
import tempfile
import re
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from pydantic import BaseModel, field_validator, field_serializer

from ...core.database import get_db
from ...models.user import User
from ...models.task import Task, TaskStatus, TaskType
from ...models.event import Event
from ...models.subtask import Subtask
from ...workers.tasks import process_event_extraction, process_video_task
from ...services.ocr import ocr_service
from .auth import get_current_user

router = APIRouter()


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename to prevent filesystem issues
    - Replace spaces with underscores
    - Remove special characters except dots, hyphens, and underscores
    - Limit length to 200 characters
    """
    # Get file extension
    name, ext = os.path.splitext(filename)
    
    # Replace spaces with underscores and remove problematic characters
    name = re.sub(r'[^\w\-_.]', '_', name)
    name = re.sub(r'_+', '_', name)  # Replace multiple underscores with single
    name = name.strip('_')  # Remove leading/trailing underscores
    
    # Limit length
    if len(name) > 200:
        name = name[:200]
    
    return f"{name}{ext}"


# Pydantic models for API
class TaskCreate(BaseModel):
    text_input: Optional[str] = None
    task_type: str = "text_input"  # text_input or image_ocr


class EventSelection(BaseModel):
    event_ids: List[int]


class TaskResponse(BaseModel):
    id: int
    title: str
    description: str
    task_type: str
    status: str
    total_events_found: int
    total_events_selected: int
    total_subtasks: int
    subtasks_completed: int
    subtasks_failed: int
    progress_percentage: float
    error_message: Optional[str] = None
    created_at: str
    
    class Config:
        from_attributes = True


class EventResponse(BaseModel):
    id: int
    event_date: str
    event_time: str
    description: str
    event_category: str
    is_selected: bool
    video_start_time: Optional[str] = None
    video_end_time: Optional[str] = None
    extracted_order: int
    paired_with_event_id: Optional[int] = None
    
    class Config:
        from_attributes = True


class SubtaskResponse(BaseModel):
    id: int
    status: str
    video_date: str
    video_start_time: str
    video_end_time: str
    camera_name: str
    public_link: Optional[str] = None
    error_message: Optional[str] = None
    processing_started_at: Optional[str] = None
    processing_completed_at: Optional[str] = None
    
    # Temporarily removed field_serializer to fix startup issues
    # @field_serializer('processing_started_at', 'processing_completed_at')
    # def serialize_datetime_fields(self, value: Optional[datetime]) -> Optional[str]:
    #     if isinstance(value, datetime):
    #         return value.isoformat()
    #     return value
    
    class Config:
        from_attributes = True


@router.post("/", response_model=TaskResponse)
async def create_task(
    text_input: str = Form(None),
    task_type: str = Form("text_input"),
    image_file: UploadFile = File(None),  # Single file for backward compatibility
    image_files: List[UploadFile] = File(None),  # Multiple files for new functionality
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new video processing task
    Multi-step process: 1) Input data, 2) Event extraction, 3) User selection, 4) Video processing
    """
    try:
        # Validate input
        if task_type == "text_input":
            if not text_input or not text_input.strip():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Text input is required for text_input type"
                )
        elif task_type == "image_ocr":
            # Determine which files to process - support both single and multiple files
            files_to_process = []
            
            # Handle backward compatibility: single image_file parameter
            if image_file and image_file.filename:
                files_to_process.append(image_file)
            
            # Handle new functionality: multiple image_files parameter
            if image_files:
                for file in image_files:
                    if file and file.filename:  # Skip empty file entries
                        files_to_process.append(file)
            
            # Validate that at least one file is provided
            if not files_to_process:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="At least one image file is required for image_ocr type"
                )
            
            # Check if OCR service is available
            if not hasattr(ocr_service, 'available') or not ocr_service.available:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="OCR service is not available. Please contact support."
                )
            
            # Validate all image formats
            for file in files_to_process:
                if not ocr_service.validate_image_format(file.filename):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Unsupported image format '{file.filename}'. Supported: {', '.join(ocr_service.get_supported_formats())}"
                    )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid task_type. Must be 'text_input' or 'image_ocr'"
            )
        
        # Create task record
        try:
            task = Task(
                user_id=current_user.id,
                title=f"Video Processing Task - {task_type}",
                description=f"Extracting events from {'text' if task_type == 'text_input' else 'image'}",
                task_type=TaskType.TEXT_INPUT if task_type == "text_input" else TaskType.IMAGE_OCR,
                raw_input_text=text_input if task_type == "text_input" else None,
                status=TaskStatus.PENDING
            )
            
            db.add(task)
            db.flush()  # Get the task ID
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to create task record: {str(e)}"
            )
        
        # Handle image upload(s) for OCR
        if task_type == "image_ocr" and files_to_process:
            try:
                # Use directory within app volume that both FastAPI and Celery can access
                shared_dir = "/app/uploads"
                os.makedirs(shared_dir, mode=0o755, exist_ok=True)
                
                # Create task-specific directory for multiple files
                task_dir = os.path.join(shared_dir, f"task_{task.id}")
                os.makedirs(task_dir, mode=0o755, exist_ok=True)
                
                saved_file_paths = []
                filenames = []
                
                # Process all files (single or multiple)
                for i, file in enumerate(files_to_process):
                    # Sanitize filename to prevent filesystem issues
                    safe_filename = sanitize_filename(file.filename)
                    image_path = os.path.join(task_dir, f"{i}_{safe_filename}")
                    
                    with open(image_path, "wb") as buffer:
                        content = await file.read()
                        buffer.write(content)
                    
                    saved_file_paths.append(image_path)
                    filenames.append(file.filename)
                
                # Store file paths (comma-separated for multiple files)
                task.input_file_path = ",".join(saved_file_paths)
                
                # Update description based on number of files
                if len(files_to_process) == 1:
                    task.description = f"Extracting events from image: {filenames[0]}"
                else:
                    task.description = f"Extracting events from {len(files_to_process)} images: {', '.join(filenames[:3])}" + ("..." if len(filenames) > 3 else "")
                    
            except Exception as e:
                db.rollback()
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Failed to save uploaded image(s): {str(e)}"
                )
        
        try:
            db.commit()
            db.refresh(task)
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to save task: {str(e)}"
            )
        
        # Queue event extraction task
        try:
            process_event_extraction.delay(task.id, {
                "task_type": task_type,
                "text_input": text_input,
                "image_path": task.input_file_path if task_type == "image_ocr" else None
            })
        except Exception as e:
            # Task was created but queuing failed - update task status
            try:
                task.status = TaskStatus.FAILED
                task.error_message = f"Failed to queue processing task: {str(e)}"
                db.commit()
            except:
                pass  # Ignore errors when updating error status
            
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Task created but processing could not be started: {str(e)}"
            )
        
        task_dict = {
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "task_type": task.task_type.value,
            "status": task.status.value,
            "total_events_found": task.total_events_found,
            "total_events_selected": task.total_events_selected,
            "total_subtasks": task.total_subtasks,
            "subtasks_completed": task.subtasks_completed,
            "subtasks_failed": task.subtasks_failed,
            "progress_percentage": task.progress_percentage,
            "error_message": task.error_message,
            "created_at": task.created_at.isoformat() if task.created_at else None
        }
        return TaskResponse(**task_dict)
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create task: {str(e)}"
        )


@router.get("/", response_model=List[TaskResponse])
async def get_user_tasks(
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all tasks for current user"""
    tasks = db.query(Task)\
        .filter(Task.user_id == current_user.id)\
        .order_by(Task.created_at.desc())\
        .offset(skip)\
        .limit(limit)\
        .all()
    
    task_responses = []
    for task in tasks:
        task_dict = {
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "task_type": task.task_type.value,
            "status": task.status.value,
            "total_events_found": task.total_events_found,
            "total_events_selected": task.total_events_selected,
            "total_subtasks": task.total_subtasks,
            "subtasks_completed": task.subtasks_completed,
            "subtasks_failed": task.subtasks_failed,
            "progress_percentage": task.progress_percentage,
            "error_message": task.error_message,
            "created_at": task.created_at.isoformat() if task.created_at else None
        }
        task_responses.append(TaskResponse(**task_dict))
    return task_responses


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get specific task by ID"""
    task = db.query(Task)\
        .filter(Task.id == task_id, Task.user_id == current_user.id)\
        .first()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    task_dict = {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "task_type": task.task_type.value,
        "status": task.status.value,
        "total_events_found": task.total_events_found,
        "total_events_selected": task.total_events_selected,
        "total_subtasks": task.total_subtasks,
        "subtasks_completed": task.subtasks_completed,
        "subtasks_failed": task.subtasks_failed,
        "progress_percentage": task.progress_percentage,
        "error_message": task.error_message,
        "created_at": task.created_at.isoformat() if task.created_at else None
    }
    return TaskResponse(**task_dict)


@router.get("/{task_id}/events", response_model=List[EventResponse])
async def get_task_events(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get events extracted for a specific task"""
    # Verify task ownership
    task = db.query(Task)\
        .filter(Task.id == task_id, Task.user_id == current_user.id)\
        .first()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    events = db.query(Event)\
        .filter(Event.task_id == task_id)\
        .order_by(Event.extracted_order)\
        .all()
    
    # Convert Event objects to EventResponse with all required fields
    event_responses = []
    for event in events:
        event_dict = {
            "id": event.id,
            "event_date": event.event_date,
            "event_time": event.event_time,
            "description": event.description,
            "event_category": event.event_category or "general",
            "is_selected": event.is_selected,
            "video_start_time": event.video_start_time,
            "video_end_time": event.video_end_time,
            "extracted_order": event.extracted_order,
            "paired_with_event_id": event.paired_with_event_id
        }
        event_responses.append(EventResponse(**event_dict))
    
    return event_responses


@router.post("/{task_id}/select-events")
async def select_events_for_processing(
    task_id: int,
    event_selection: EventSelection,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Select events for video processing (Step 3 of the workflow)
    This triggers the actual video download and processing
    """
    # Verify task ownership
    task = db.query(Task)\
        .filter(Task.id == task_id, Task.user_id == current_user.id)\
        .first()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    if task.status != TaskStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Task is not ready for event selection. Current status: {task.status.value}"
        )
    
    if not event_selection.event_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one event must be selected"
        )
    
    # Validate that all event IDs belong to this task
    events = db.query(Event)\
        .filter(Event.id.in_(event_selection.event_ids), Event.task_id == task_id)\
        .all()
    
    if len(events) != len(event_selection.event_ids):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="One or more event IDs are invalid"
        )
    
    # Check if user has configured cameras
    if not current_user.cameras:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No cameras configured. Please add cameras before processing videos."
        )
    
    try:
        # Queue video processing task
        process_video_task.delay(task_id, event_selection.event_ids)
        
        return {
            "success": True,
            "message": f"Video processing started for {len(event_selection.event_ids)} events",
            "task_id": task_id,
            "selected_events": len(event_selection.event_ids)
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start video processing: {str(e)}"
        )


@router.get("/{task_id}/subtasks", response_model=List[SubtaskResponse])
async def get_task_subtasks(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all subtasks (individual video processing jobs) for a task"""
    # Verify task ownership
    task = db.query(Task)\
        .filter(Task.id == task_id, Task.user_id == current_user.id)\
        .first()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    subtasks = db.query(Subtask)\
        .join(Subtask.camera)\
        .filter(Subtask.task_id == task_id)\
        .all()
    
    # Format response with camera name
    subtask_responses = []
    for subtask in subtasks:
        subtask_dict = {
            "id": subtask.id,
            "status": subtask.status.value,
            "video_date": subtask.video_date,
            "video_start_time": subtask.video_start_time,
            "video_end_time": subtask.video_end_time,
            "camera_name": subtask.camera.name,
            "public_link": subtask.public_link,
            "error_message": subtask.error_message,
            "processing_started_at": subtask.processing_started_at,
            "processing_completed_at": subtask.processing_completed_at
        }
        subtask_responses.append(subtask_dict)
    
    return subtask_responses


@router.delete("/{task_id}")
async def delete_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a task and all associated data"""
    # Verify task ownership
    task = db.query(Task)\
        .filter(Task.id == task_id, Task.user_id == current_user.id)\
        .first()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    try:
        # TODO: Cancel running Celery tasks
        # TODO: Clean up uploaded files and temporary data
        
        db.delete(task)
        db.commit()
        
        return {
            "success": True,
            "message": "Task deleted successfully",
            "task_id": task_id
        }
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete task: {str(e)}"
        )


@router.post("/{task_id}/cancel")
async def cancel_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Cancel a running task"""
    # Verify task ownership
    task = db.query(Task)\
        .filter(Task.id == task_id, Task.user_id == current_user.id)\
        .first()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    if task.status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Task cannot be cancelled. Current status: {task.status.value}"
        )
    
    try:
        # TODO: Cancel running Celery tasks
        # Cancel subtasks
        subtasks = db.query(Subtask).filter(Subtask.task_id == task_id).all()
        for subtask in subtasks:
            if subtask.celery_task_id:
                # TODO: Cancel Celery task
                pass
        
        # Update task status
        task.status = TaskStatus.CANCELLED
        db.commit()
        
        return {
            "success": True,
            "message": "Task cancelled successfully",
            "task_id": task_id
        }
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to cancel task: {str(e)}"
        )


@router.get("/{task_id}/status")
async def get_task_status(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get real-time task status (for polling or WebSocket updates)"""
    # Verify task ownership
    task = db.query(Task)\
        .filter(Task.id == task_id, Task.user_id == current_user.id)\
        .first()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Get subtask statuses
    subtasks = db.query(Subtask).filter(Subtask.task_id == task_id).all()
    subtask_statuses = {}
    for subtask in subtasks:
        subtask_statuses[subtask.id] = {
            "status": subtask.status.value,
            "progress": "completed" if subtask.status.value == "completed" else "in_progress"
        }
    
    return {
        "task_id": task_id,
        "status": task.status.value,
        "progress_percentage": task.progress_percentage,
        "total_events_found": task.total_events_found,
        "total_events_selected": task.total_events_selected,
        "total_subtasks": task.total_subtasks,
        "subtasks_completed": task.subtasks_completed,
        "subtasks_failed": task.subtasks_failed,
        "subtask_statuses": subtask_statuses,
        "error_message": task.error_message,
        "last_updated": task.updated_at.isoformat() if task.updated_at else None
    }