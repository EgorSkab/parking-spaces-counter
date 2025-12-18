# Kursach Parking Services

Parking services project with vision processing and API, running in 3 Docker containers.

## Architecture

The project consists of 3 containers:

1. **postgres** - PostgreSQL database
2. **vision-scheduler** - Vision processing with YOLO12 model + scheduler (runs every 2 minutes)
3. **api-web** - Django REST API and web interface

## Setup

1. Copy `.env.example` to `.env` and configure:
   ```bash
   cp .env.example .env
   ```

2. Update `.env` with your configuration:
   - Database credentials
   - Camera configuration (CAMERA_CONF)
   - YOLO model path
   - Django secret key

3. Place your YOLO model file (`yolov12x.pt`) in the project root

4. Build and run:
   ```bash
   docker-compose up --build
   ```

## Environment Variables

- `POSTGRES_USER` - PostgreSQL username
- `POSTGRES_PASSWORD` - PostgreSQL password
- `POSTGRES_DB` - Database name
- `POSTGRES_PORT` - PostgreSQL port (default: 5432)
- `API_PORT` - API port (default: 8080)
- `SECRET_KEY` - Django secret key
- `DEBUG` - Debug mode (True/False)
- `ALLOWED_HOSTS` - Comma-separated list of allowed hosts
- `CAMERA_CONF` - JSON string with camera configuration
- `YOLO_PATH` - Path to YOLO model file (default: /app/yolov12x.pt)
- `DATABASE_URL` - Full database URL (auto-configured from POSTGRES_* vars)

## API Endpoints

- `GET /api/` - API root endpoint with information about available endpoints
- `POST /api/v1/parking_section/` - Create or update parking sections
- `GET /api/v1/parking_state/` - Get current parking states
- `/admin/` - Django admin interface

API доступен по адресу: `http://server:8080/api/`

## Vision Processing

The vision-scheduler container:
- Runs YOLO12 model every 2 minutes
- Processes camera images
- Updates parking states in the database
- Uses APScheduler instead of Celery (no Redis needed)

## Development

To run migrations:
```bash
docker-compose exec api-web python manage.py migrate
```

To create superuser:
```bash
docker-compose exec api-web python manage.py createsuperuser
```

