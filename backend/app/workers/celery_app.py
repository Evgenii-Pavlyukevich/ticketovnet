from celery import Celery
from kombu import Queue

from ..core.config import settings

# Create Celery app
celery_app = Celery("wb_video_cutter")

# Configure Celery
celery_app.conf.update(
    # Broker and result backend
    broker_url=settings.CELERY_BROKER_URL,
    result_backend=settings.CELERY_RESULT_BACKEND,
    
    # Task settings
    task_serializer='json',
    result_serializer='json',
    accept_content=['json'],
    
    # Enable async task support
    task_always_eager=False,
    worker_pool='asyncio',
    
    # Time limits
    task_soft_time_limit=settings.CELERY_TASK_SOFT_TIME_LIMIT,
    task_time_limit=settings.CELERY_TASK_TIME_LIMIT,
    
    # Task routing
    task_routes={
        'app.workers.tasks.process_video_task': {'queue': 'video_processing'},
        'app.workers.tasks.process_event_extraction': {'queue': 'event_extraction'},
        'app.workers.tasks.upload_to_yandex_disk': {'queue': 'file_upload'},
        'process_single_video': {'queue': 'video_processing'},
    },
    
    # Queue configuration
    task_default_queue='default',
    task_queues=(
        Queue('default'),
        Queue('video_processing', routing_key='video_processing'),
        Queue('event_extraction', routing_key='event_extraction'),
        Queue('file_upload', routing_key='file_upload'),
    ),
    
    # Worker settings
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    worker_max_tasks_per_child=100,
    
    # Monitoring
    worker_send_task_events=True,
    task_send_sent_event=True,
    
    # Timezone
    timezone='UTC',
    enable_utc=True,
    
    # Result expiration
    result_expires=3600,  # 1 hour
    
    # Retry settings
    task_annotations={
        '*': {
            'rate_limit': '10/s',
            'max_retries': 3,
            'default_retry_delay': 60,
        },
        'app.workers.tasks.process_video_task': {
            'rate_limit': '2/s',  # Limit video processing tasks
            'max_retries': 2,
            'default_retry_delay': 300,  # 5 minutes
        },
    },
    
    # Beat schedule (for periodic tasks)
    beat_schedule={
        'cleanup-expired-tasks': {
            'task': 'app.workers.tasks.cleanup_expired_tasks',
            'schedule': 3600.0,  # Run every hour
        },
        'cleanup-temp-files': {
            'task': 'app.workers.tasks.cleanup_temp_files',
            'schedule': 1800.0,  # Run every 30 minutes
        },
    },
)

# Import tasks to register them
from . import tasks  # noqa
from . import video_processing  # noqa