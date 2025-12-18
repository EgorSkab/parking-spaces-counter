# Architecture Overview

## Container Structure

The project has been reorganized from 5 containers to 3 containers:

### Previous Setup (5 containers):
1. `db_postgres` - PostgreSQL database
2. `web` - Django web server
3. `redis` - Redis for Celery broker
4. `celerybeat` - Celery beat scheduler
5. `celery` - Celery worker

### New Setup (3 containers):
1. **postgres** - PostgreSQL database
2. **vision-scheduler** - Vision processing + scheduler (combines celerybeat + celery)
3. **api-web** - Django REST API and web interface

## Key Changes

### 1. Removed Redis/Celery Dependency
- Replaced Celery with APScheduler
- No need for Redis broker
- Simpler architecture with fewer moving parts

### 2. Vision-Scheduler Container
- Runs YOLO12 model processing
- Uses APScheduler to run tasks every 2 minutes
- Handles all vision processing logic
- Connects directly to PostgreSQL database

### 3. API-Web Container
- Lightweight Django application
- Only includes API dependencies (no vision libraries)
- Faster startup and smaller image size
- Serves REST API and admin interface

## File Structure

```
kursach/
├── docker-compose.yml          # 3-container orchestration
├── pyproject.toml              # Dependencies (no Celery/Redis)
├── manage.py                   # Django management
├── bin/
│   └── run_vision_scheduler.py # APScheduler script
├── docker/
│   ├── Dockerfile.vision       # Vision container
│   └── Dockerfile.api         # API container
└── parking_services/
    ├── settings.py             # No Celery/Redis config
    ├── core/
    │   ├── tasks.py            # Simple function (no @app.task)
    │   └── vision/
    └── api/
```

## Benefits

1. **Simpler**: Fewer containers to manage
2. **Faster**: No Redis overhead
3. **Easier to deploy**: Less configuration needed
4. **Resource efficient**: Smaller container images
5. **Self-contained**: Vision processing is isolated

## Migration Notes

- Celery tasks are now simple Python functions
- Scheduler runs in the same process as vision processing
- No need for Redis connection strings
- Database connection is direct (no broker)

