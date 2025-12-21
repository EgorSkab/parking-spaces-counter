# Code Documentation

Detailed documentation of all files, classes, and functions in the Parking Spaces Counter project.

## 📁 Project Structure Overview

```
parking-spaces-counter/
├── bin/                          # Executable scripts
├── docker/                       # Docker container definitions
├── parking_services/            # Main Django application
│   ├── api/                     # REST API application
│   ├── core/                    # Core business logic
│   │   └── vision/             # Computer vision components
│   ├── settings.py             # Django configuration
│   └── urls.py                 # URL routing
├── templates/                   # Django HTML templates
├── static/                      # Static assets (CSS, JS, images)
├── sections.conf               # Parking sections configuration
├── docker-compose.yml          # Container orchestration
├── pyproject.toml              # Python dependencies
└── README.md                   # User documentation
```

## Detailed File Documentation

### Core Scripts (`bin/`)

#### `run_vision_scheduler.py`
**Purpose**: Entry point for the vision processing scheduler.

**Functionality**:
- Sets up Django environment
- Initializes APScheduler
- Runs vision processing tasks every 2 minutes
- Provides continuous monitoring loop

**Key Components**:
- `run_vision_task()`: Executes the vision processing pipeline
- APScheduler configuration for periodic execution

### Docker Configuration (`docker/`)

#### `Dockerfile.api`
**Purpose**: Defines the container image for the Django web application.

**Features**:
- Python 3.12 slim base image
- Installs Django and API dependencies
- Configures for web serving
- Includes system dependencies (PostgreSQL client)

#### `Dockerfile.vision`
**Purpose**: Defines the container image for computer vision processing.

**Features**:
- Python 3.12 slim base image
- Installs OpenCV, YOLO, and vision libraries
- Includes FFmpeg for video processing
- Optimized for computer vision workloads

### Django Application (`parking_services/`)

#### `settings.py`
**Purpose**: Main Django configuration file.

**Key Settings**:
- Database configuration (PostgreSQL)
- Installed applications
- REST Framework configuration
- Camera configuration loading
- YOLO model path configuration

**Environment Variables**:
- `CAMERA_CONF`: JSON configuration for camera connections
- `YOLO_PATH`: Path to YOLO model file
- `DATABASE_URL`: PostgreSQL connection string

#### `urls.py`
**Purpose**: Root URL configuration for the Django project.

**Routes**:
- `/admin/`: Django admin interface
- `/api/`: REST API endpoints (delegated to api app)
- Core application URLs (editor, sections management)

### Core Application (`parking_services/core/`)

#### `models.py`
**Purpose**: Database models defining the data structure.

##### `ParkingSection` Model
**Fields**:
- `name`: Primary key, unique identifier (CharField)
- `verbose_name`: Human-readable name (CharField, optional)
- `capacity`: Maximum parking spaces (SmallIntegerField)

**Purpose**: Defines parking areas and their properties.

##### `ParkingState` Model
**Fields**:
- `section`: Foreign key to ParkingSection
- `free_places`: Number of available spaces (SmallIntegerField)
- `created_photo_at`: Timestamp of measurement (DateTimeField)

**Purpose**: Stores real-time parking occupancy data.

**Meta Options**:
- Ordered by creation time (newest first)
- Latest record accessible via `get_latest_by`

#### `views.py`
**Purpose**: Django views for web interface and camera operations.

##### Web Interface Views

###### `parking_sections_list(request)`
**Purpose**: Displays all parking sections in a list view.

**Template**: `core/parking_sections_list.html`
**Context**: `{'sections': sections}`

###### `parking_section_create(request)`
**Purpose**: Handles creation of new parking sections.

**Methods**: POST only
**Validation**: Name uniqueness, capacity validation
**Redirects**: To sections list on success

###### `parking_section_edit(request, name)`
**Purpose**: Edits existing parking section properties.

**Parameters**: `name` (section identifier)
**Validation**: Capacity must be non-negative

###### `parking_section_delete(request, name)`
**Purpose**: Removes parking section from database.

**Parameters**: `name` (section identifier)
**Safety**: Confirmation required (not implemented in view)

##### Camera and Editor Views

###### `graphical_editor(request)`
**Purpose**: Main graphical editor interface for defining parking polygons.

**Functionality**:
- Loads camera configuration
- Merges with sections.conf data
- Serves interactive editor interface

**Context**:
- `camera_conf`: Camera configuration JSON
- `sections`: Database sections
- `sections_data`: Merged configuration

**Template**: `core/graphical_editor.html`

###### `capture_video_frame(request)`
**Purpose**: Provides current camera frame for the editor.

**Returns**: JSON with base64-encoded JPEG image
**Error Handling**: Returns error messages for camera failures

**Response Format**:
```json
{
  "image": "data:image/jpeg;base64,...",
  "width": 1920,
  "height": 1080
}
```

###### `save_sections_config(request)`
**Purpose**: Saves parking section configuration to `sections.conf`.

**Functionality**:
- Validates section data
- Writes JSON configuration file
- Updates database records
- Provides atomic save operation

#### `tasks.py`
**Purpose**: Vision processing tasks executed by the scheduler.

##### `update_parking_places()`
**Purpose**: Main vision processing pipeline.

**Process**:
1. Loads camera configuration from `sections.conf`
2. Initializes camera cluster
3. Runs YOLO inference on camera frames
4. Calculates parking occupancy per section
5. Saves results to database

**Error Handling**: Falls back to default configuration if `sections.conf` missing

##### `load_camera_config_from_sections()`
**Purpose**: Loads camera configuration with polygon data from `sections.conf`.

**Functionality**:
- Reads JSON configuration file
- Merges polygon data with database sections
- Creates camera objects with section definitions

##### `get_sections_conf_path()`
**Purpose**: Determines the correct path to `sections.conf` based on environment.

**Logic**:
- Docker: `/app/sections.conf`
- Development: `BASE_DIR.parent/sections.conf`

##### `_create_initial_sections_conf()`
**Purpose**: Creates initial `sections.conf` with a full-frame section.

**Process**:
1. Captures camera frame to determine resolution
2. Creates polygon covering full frame with margins
3. Saves configuration file

### Computer Vision (`parking_services/core/vision/`)

#### `camera.py`
**Purpose**: Camera handling and computer vision processing.

##### `Camera` Class
**Purpose**: Represents a single camera feed and its parking sections.

**Attributes**:
- `connection`: RTSP/HTTP stream URL
- `sections`: List of parking sections with polygons
- `frame_image`: Current camera frame (PIL Image)

**Methods**:

###### `image` (property)
**Purpose**: Captures current frame from camera stream.

**Process**:
1. Opens camera connection
2. Reads multiple frames to handle corrupted ones
3. Converts to RGB PIL Image
4. Returns processed image

**Error Handling**: Falls back to test pattern on failure

###### `show_sections()`
**Purpose**: Debug method to display camera frame with section overlays.

**Note**: Currently unused in production

##### `Sector` Class
**Purpose**: Represents a parking section with geometric properties.

**Attributes**:
- `name`: Section identifier
- `points`: Polygon vertices as coordinate tuples
- `polygon`: SymPy Polygon object for geometric operations
- `db_obj`: Reference to database ParkingSection

##### `CameraCluster` Class
**Purpose**: Manages multiple cameras and coordinates vision processing.

**Methods**:

###### `images` (property)
**Purpose**: Captures frames from all cameras.

**Returns**: List of PIL Images, one per camera

###### `get_parking_states_by_sectors(results)`
**Purpose**: Processes YOLO results to calculate parking occupancy.

**Process**:
1. Iterates through camera results
2. Calls `divide_by_sectors` for each camera
3. Aggregates ParkingState objects
4. Returns database-ready objects

#### `logic.py`
**Purpose**: Vision processing logic (currently minimal).

**Note**: Most logic moved to `camera.py`. This file contains placeholder code.

### REST API (`parking_services/api/`)

#### `v1/serializers/`

##### `parking_section.py`
**Purpose**: Serialization for ParkingSection model.

**Fields**: All model fields included
**Usage**: CRUD operations on parking sections

##### `parking_state.py`
**Purpose**: Serialization for ParkingState model.

**Fields**: Includes related section data
**Usage**: API responses for parking occupancy

#### `v1/views/`

##### `parking_section.py`
**Purpose**: REST API for parking section management.

**Provides**: Full CRUD operations via ViewSet

##### `parking_state.py`
**Purpose**: REST API for parking state data.

**Features**:
- Read-only access to current parking states
- Returns most recent measurements (within 1 second window)
- Optimized queries with select_related

**Key Method**: `get_queryset()`
- Filters for latest measurements only
- Prevents duplicate/old data in responses

#### `v1/urls.py`
**Purpose**: URL routing for API version 1.

**Routes**:
- `parking-states/`: ParkingStateViewSet
- `parking-sections/`: ParkingSectionViewSet (if implemented)

### Templates (`templates/`)

#### `core/graphical_editor.html`
**Purpose**: Interactive web interface for parking section management.

**Features**:
- Canvas-based polygon editor
- Real-time camera feed display
- Multiple editing modes (View, Edit, Add)
- Point manipulation with visual feedback
- Configuration persistence

**JavaScript Components**:
- Canvas rendering with image scaling
- Mouse event handling for polygon editing
- Real-time camera frame updates
- Form validation and saving

**Key Functions**:
- `loadVideoFrame()`: Fetches and displays camera frames
- `draw()`: Renders polygons and points on canvas
- `handleMouseDown/Up/Move`: Point manipulation logic
- `saveConfiguration()`: Persists changes to server

#### `core/parking_section_form.html`
**Purpose**: HTML form for creating/editing parking sections.

**Fields**:
- Name/ID (required, unique)
- Verbose name (optional)
- Capacity (number, non-negative)

#### `core/parking_sections_list.html`
**Purpose**: Administrative list view of all parking sections.

**Features**:
- Table display with section details
- Edit/delete action buttons
- Links to graphical editor

### Configuration Files

#### `sections.conf`
**Purpose**: Persistent storage for parking section configurations.

**Format**: JSON
```json
{
  "sections": [
    {
      "name": "parking_lot_a",
      "verbose_name": "Main Parking Lot",
      "capacity": 50,
      "polygon": [[10, 10], [200, 10], [200, 100], [10, 100]]
    }
  ]
}
```

**Created by**: Graphical editor save operation
**Read by**: Vision scheduler for processing

#### `pyproject.toml`
**Purpose**: Python project configuration and dependencies.

**Sections**:
- `[project]`: Basic project metadata
- `[project.optional-dependencies]`: Feature-specific packages
- `[build-system]`: Packaging configuration

**Dependency Groups**:
- `django`: Web framework and database libraries
- `orangepi`: Computer vision libraries (OpenCV, YOLO)
- `scheduler`: APScheduler for task automation

### Container Orchestration

#### `docker-compose.yml`
**Purpose**: Defines and orchestrates Docker containers.

**Services**:

##### `postgres`
**Purpose**: PostgreSQL database container.

**Configuration**:
- Official PostgreSQL 16 image
- Persistent data volume
- Health check for startup ordering
- Environment variables for database setup

##### `vision-scheduler`
**Purpose**: Computer vision processing and scheduling.

**Features**:
- Custom vision container image
- APScheduler for periodic tasks
- Direct database access
- YOLO model mounting
- Camera configuration access

##### `editor-web`
**Purpose**: Django web application container.

**Features**:
- Custom API container image
- Django development server
- Template and static file mounting
- Database connectivity
- Camera configuration access

**Volumes**:
- `./:/app`: Mounts entire project directory
- Ensures `sections.conf` persistence

### Utility Functions

#### Path Resolution
- `get_sections_conf_path()`: Environment-aware configuration file location
- Handles both Docker and development environments

#### Configuration Management
- `load_camera_config_from_sections()`: Merges file and database configuration
- `save_sections_config()`: Atomic configuration updates

#### Error Handling
- Graceful fallbacks for missing configuration files
- Automatic initial configuration creation
- Comprehensive logging for debugging

### Data Flow

1. **Camera Feed** → `Camera.image` → PIL Image
2. **YOLO Processing** → `Camera.divide_by_sectors` → Occupancy counts
3. **Database Storage** → `ParkingState.objects.bulk_create`
4. **API Access** → `ParkingStateViewSet` → JSON responses
5. **Web Interface** → `graphical_editor.html` → Interactive editing

### Architecture Decisions

#### Separation of Concerns
- **Vision processing**: Isolated in dedicated container
- **Web interface**: Lightweight Django application
- **Database**: Shared PostgreSQL instance

#### Configuration Management
- **Database**: User-editable properties (names, capacity)
- **File system**: Polygon coordinates (sections.conf)
- **Environment**: Camera connections and system settings

#### Error Resilience
- Automatic fallback configurations
- Test patterns for camera failures
- Graceful degradation on component failures

This documentation provides a comprehensive overview of every component in the Parking Spaces Counter system, enabling developers to understand, maintain, and extend the codebase effectively.
