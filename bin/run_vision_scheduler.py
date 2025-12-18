#!/usr/bin/env python
"""
Vision scheduler that runs YOLO model every 2 minutes.
Replaces Celery beat + worker with a simple APScheduler-based solution.
"""
import os
import sys
import django
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger

# Setup Django
sys.path.insert(0, '/app')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'parking_services.settings')
django.setup()

from parking_services.core.tasks import update_parking_places

def run_vision_task():
    """Execute the vision processing task."""
    try:
        print("Starting vision processing task...")
        update_parking_places()
        print("Vision processing task completed successfully.")
    except Exception as e:
        print(f"Error in vision processing task: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    print("Starting vision scheduler...")
    print("Will run vision processing every 2 minutes.")
    
    scheduler = BlockingScheduler()
    
    # Schedule the task to run every 2 minutes
    scheduler.add_job(
        run_vision_task,
        trigger=IntervalTrigger(minutes=2),
        id='vision_processing',
        name='Process parking images with YOLO',
        replace_existing=True
    )
    
    # Run once immediately on startup
    print("Running initial vision processing...")
    run_vision_task()
    
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        print("Scheduler stopped.")
        scheduler.shutdown()

