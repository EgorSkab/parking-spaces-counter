# Parking Spaces Counter

A comprehensive parking space monitoring system that uses computer vision to automatically detect and count vehicles in parking areas. The system provides real-time occupancy tracking through a web interface and REST API.

## Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [Usage](#usage)
- [API Documentation](#api-documentation)
- [Development](#development)
- [Deployment](#deployment)
- [Troubleshooting](#troubleshooting)
- [Documentation](#documentation)

## Features

- **Real-time Vehicle Detection**: Uses YOLOv12 for accurate car detection
- **Web-based Parking Section Editor**: Interactive graphical interface for defining parking areas
- **REST API**: Full API for integrating with external systems
- **Automated Monitoring**: Scheduled vision processing every 2 minutes
- **Docker Containerization**: Easy deployment and scaling
- **PostgreSQL Database**: Robust data storage with Django ORM
- **Multi-camera Support**: Can monitor multiple camera feeds simultaneously

## Architecture

### Container Structure

The application runs in 3 Docker containers:

1. **postgres** - PostgreSQL database
2. **vision-scheduler** - Computer vision processing + automated scheduler
3. **editor-web** - Django web application (API + graphical editor)

### Key Components

- **Computer Vision**: YOLOv12 model for vehicle detection
- **Web Interface**: Django-based graphical editor for parking section management
- **REST API**: Django REST Framework for programmatic access
- **Scheduler**: APScheduler for automated vision processing
- **Database**: PostgreSQL for persistent storage

## Prerequisites

- **Docker & Docker Compose**
- **Git**
- **At least 4GB RAM** (recommended for vision processing)
- **Camera/RTSP Stream** accessible from the host system

### System Requirements

- **Linux/macOS/Windows** with Docker support
- **x86_64 or ARM64** architecture (works on Raspberry Pi)
- **Python 3.12+** (for development)

## Quick Start

### 1. Clone and Setup

```bash
git clone github.com/EgorSkab/parking-spaces-counter
cd parking-spaces-counter
```

### 2. Configure Environment

Copy and edit the environment file:

```bash
cp .env.example .env
# Edit .env with your settings (see Configuration section below)
```

### 3. Launch Services

```bash
# Start all services
docker-compose up -d

# Check logs
docker-compose logs -f
```

### 4. Access the Application

- **Graphical Editor**: http://localhost (or your configured port)
- **REST API**: http://localhost:8080 (or your configured port)
- **Admin Interface**: http://localhost/admin

### 5. Initial Setup

1. Open the graphical editor
2. An initial full-frame section will be automatically created
3. Modify the polygon to match your actual parking areas
4. Save the configuration

## Configuration

### Environment Variables (.env file)

```bash
# Database Configuration
DATABASE_URL=postgresql://parking_db:password@postgres:5432/parking_db
POSTGRES_USER=parking_db
POSTGRES_DB=parking_db
POSTGRES_PASSWORD=password
POSTGRES_PORT=5433

# Django Settings
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1,your-domain.com

# Camera Configuration (JSON format)
CAMERA_CONF={"cameras":[{"connection":"rtsp://username:password@camera-ip/live/ch0","sections":[]}]}

# YOLO Model Path
YOLO_PATH=/app/yolov12x.pt
```

### Camera Configuration

The `CAMERA_CONF` variable defines camera connections and initial sections:

```json
{
  "cameras": [
    {
      "connection": "rtsp://username:password@camera-ip:554/live/ch0",
      "sections": []
    }
  ]
}
```

**Supported protocols:**
- RTSP streams
- HTTP/HTTPS streams
- Local camera devices (`/dev/video0`)

### Database Setup

The database is automatically created when containers start. For manual setup:

```bash
# Run migrations
docker-compose exec editor-web python manage.py migrate

# Create superuser
docker-compose exec editor-web python manage.py createsuperuser
```

## Usage

### Graphical Editor

1. **Access**: Open http://localhost in your browser
2. **Define Parking Areas**:
   - Click "Refresh Video" to load camera feed
   - Click "New Section" to create a parking area
   - Use "Add Points" mode to define the polygon boundaries
   - Use "Edit Points" mode to modify existing polygons
3. **Save Configuration**: Click "Save to sections.conf"

### API Usage

#### Get Parking States

```bash
curl -H "Authorization: Api-Key your-api-key" http://localhost:8080/api/parking-states/
```

#### Get Camera Frame

```bash
curl http://localhost/api/video-frame/
```

#### Response Format

```json
{
  "id": 1,
  "section": {
    "id": 1,
    "name": "parking_lot_a",
    "verbose_name": "Main Parking Lot",
    "capacity": 50
  },
  "free_places": 45,
  "occupied_places": 5,
  "timestamp": "2024-01-15T10:30:00Z"
}
```

## API Documentation

### Endpoints

#### Parking States
- `GET /api/parking-states/` - List all parking section states
- `GET /api/parking-states/{id}/` - Get specific section state

#### Camera Feed
- `GET /api/video-frame/` - Get current camera frame as base64 JPEG

#### Sections Management
- `GET /sections/` - List all parking sections
- `POST /sections/create/` - Create new section
- `POST /sections/{name}/edit/` - Edit section
- `POST /sections/{name}/delete/` - Delete section

#### Configuration
- `POST /api/save-sections/` - Save sections configuration to file

### Authentication

The API uses API keys for authentication. Include in headers:

```
Authorization: Api-Key your-api-key-here
```

## Development

### Local Development Setup

```bash
# Install dependencies
pip install -e .[django,orangepi,scheduler]

# Set up database
python manage.py migrate
python manage.py createsuperuser

# Run development server
python manage.py runserver

# Run vision scheduler (in another terminal)
python bin/run_vision_scheduler.py
```

### Project Structure

```
parking-spaces-counter/
├── bin/                          # Executable scripts
│   └── run_vision_scheduler.py   # APScheduler script
├── docker/                       # Docker files
│   ├── Dockerfile.api           # API container
│   └── Dockerfile.vision        # Vision container
├── parking_services/            # Main Django application
│   ├── api/                     # REST API app
│   ├── core/                    # Core functionality
│   │   ├── models.py           # Database models
│   │   ├── views.py            # Web views
│   │   ├── tasks.py            # Vision processing tasks
│   │   └── vision/             # Computer vision
│   │       ├── camera.py       # Camera handling
│   │       └── logic.py        # Vision logic
│   ├── settings.py             # Django settings
│   └── urls.py                 # URL routing
├── templates/                   # Django templates
├── static/                      # Static files
├── sections.conf               # Parking sections configuration
├── docker-compose.yml          # Container orchestration
├── pyproject.toml              # Dependencies
└── README.md                   # This file
```

### Running Tests

```bash
# Run Django tests
python manage.py test

# Run with coverage
coverage run manage.py test
coverage report
```

## Deployment

### Production Deployment

1. **Set DEBUG=False** in environment
2. **Configure ALLOWED_HOSTS** with your domain
3. **Set up HTTPS** (recommended)
4. **Configure firewall** for required ports only
5. **Set up monitoring** for container health

### Docker Compose Override

For production, create `docker-compose.prod.yml`:

```yaml
version: '3.8'
services:
  postgres:
    environment:
      - POSTGRES_PASSWORD=${PROD_DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data

  vision-scheduler:
    environment:
      - YOLO_PATH=/app/yolov12x.pt
    deploy:
      resources:
        limits:
          memory: 2G
        reservations:
          memory: 1G
```

### Scaling

The system is designed to be horizontally scalable:

- **Multiple cameras**: Add more camera entries to `CAMERA_CONF`
- **Load balancing**: Deploy multiple instances behind a load balancer
- **Database scaling**: Use PostgreSQL clustering for high availability

## Troubleshooting

### Common Issues

#### "Port already in use" Error

**Problem**: PostgreSQL port 5432 is already in use by local PostgreSQL.

**Solution**:
```bash
# Change port in .env
POSTGRES_PORT=5433

# Restart containers
docker-compose down && docker-compose up -d
```

#### "Camera connection failed" Error

**Problem**: Cannot connect to RTSP stream.

**Solutions**:
- Check camera credentials and URL
- Verify network connectivity to camera
- Try different RTSP transport: `rtsp://user:pass@ip:554/live/ch0?tcp`

#### "sections.conf file not found" Error

**Problem**: Configuration file missing.

**Solution**: The file is automatically created on first run. If issues persist:

```bash
# Manually create initial config
docker-compose exec vision-scheduler touch /app/sections.conf
```

#### Vision Processing Not Working

**Problem**: No car detection or section updates.

**Check**:
```bash
# Check vision scheduler logs
docker-compose logs vision-scheduler

# Verify YOLO model exists
docker-compose exec vision-scheduler ls -la /app/yolov12x.pt
```

### Logs and Monitoring

```bash
# View all logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f vision-scheduler

# Check container health
docker-compose ps
```

### Performance Tuning

- **Vision Processing**: Adjust YOLO confidence threshold in `tasks.py`
- **Database**: Monitor query performance with Django Debug Toolbar
- **Memory**: Vision processing needs ~2GB RAM, adjust container limits accordingly

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

### Code Style

- Follow PEP 8 for Python code
- Use meaningful variable names
- Add docstrings to functions and classes
- Keep functions small and focused

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- **YOLOv12**: Ultralytics for the computer vision model
- **Django**: Web framework
- **OpenCV**: Computer vision library
- **PostgreSQL**: Database system

## Documentation

- **[CODE_DOCUMENTATION.md](CODE_DOCUMENTATION.md)** - Detailed code documentation with file and function descriptions
- **[ARCHITECTURE.md](ARCHITECTURE.md)** - System architecture and design decisions

---

## Support

For issues, questions, or contributions:

1. Check the [Troubleshooting](#-troubleshooting) section
2. Review the [CODE_DOCUMENTATION.md](CODE_DOCUMENTATION.md) for technical details
3. Create an issue in the repository

## Contributing

We welcome contributions! Please see our contributing guidelines and code of conduct.

---

**Built with Django, OpenCV, and YOLO**