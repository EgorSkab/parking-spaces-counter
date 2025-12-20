import os
import json
from pathlib import Path
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from parking_services.core.models import ParkingState, ParkingSection
from parking_services.core.vision.camera import CameraCluster, Camera

from ultralytics import YOLO


def get_sections_conf_path():
    """Get the path to sections.conf file."""
    # In Docker environment, always use /app/sections.conf
    if str(settings.BASE_DIR) == '/app':
        return '/app/sections.conf'

    # For development, use project root
    return os.path.join(settings.BASE_DIR.parent, 'sections.conf')


def _create_initial_sections_conf(sections_conf_path):
    """Create initial sections.conf with a full-frame section."""
    # Try to get camera resolution by creating a temporary camera instance
    try:
        temp_camera = Camera(settings.CAMERA_CONF["cameras"][0]["connection"], [])
        image = temp_camera.image
        width, height = image.size

        # Create full-frame polygon (with small margin to avoid edge issues)
        margin = 10
        full_frame_polygon = [
            [margin, margin],
            [width - margin, margin],
            [width - margin, height - margin],
            [margin, height - margin]
        ]
    except Exception as e:
        print(f"Could not get camera resolution for initial section: {e}")
        # Fallback to common camera resolutions if camera access fails
        width, height = 1920, 1080  # Common HD resolution
        full_frame_polygon = [
            [10, 10],
            [1910, 10],
            [1910, 1070],
            [10, 1070]
        ]

    initial_config = {
        "sections": [
            {
                "name": "initial_section",
                "verbose_name": "Initial Section",
                "capacity": 0,
                "polygon": full_frame_polygon
            }
        ]
    }

    # Ensure directory exists
    os.makedirs(os.path.dirname(sections_conf_path), exist_ok=True)

    # Write the initial configuration
    with open(sections_conf_path, 'w') as f:
        json.dump(initial_config, f, indent=2)

    print(f"Created initial sections.conf at {sections_conf_path} with full-frame section ({width}x{height})")


def load_camera_config_from_sections():
    """Load camera configuration from sections.conf file."""
    sections_conf_path = get_sections_conf_path()

    if not os.path.exists(sections_conf_path):
        # Create initial sections.conf with a full-frame section
        _create_initial_sections_conf(sections_conf_path)

    try:
        with open(sections_conf_path, 'r') as f:
            config = json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        raise ImproperlyConfigured(f"Error reading sections.conf: {e}")

    sections_data = config.get('sections', [])
    if not sections_data:
        # Create initial section if file exists but is empty
        _create_initial_sections_conf(sections_conf_path)
        with open(sections_conf_path, 'r') as f:
            config = json.load(f)
        sections_data = config.get('sections', [])

    # Group sections by camera (for now, assume all sections belong to camera 0)
    camera_config = {
        "cameras": [{
            "connection": settings.CAMERA_CONF["cameras"][0]["connection"],  # Use connection from settings
            "sections": []
        }]
    }

    section_name_mapping = {section.name: section for section in ParkingSection.objects.all()}

    for section_data in sections_data:
        section_name = section_data.get('name')
        if section_name in section_name_mapping:
            db_section = section_name_mapping[section_name]
            camera_config["cameras"][0]["sections"].append({
                "name": section_name,
                "polygon": section_data.get('polygon', []),
                "db_obj": db_section
            })

    return camera_config


def update_parking_places() -> None:
    """
    Update parking places by processing camera images with YOLO model.
    This function is called by the scheduler every 2 minutes.
    """
    try:
        all_cameras_config = load_camera_config_from_sections()
    except ImproperlyConfigured as e:
        print(f"Configuration error: {e}")
        print("Falling back to default camera config...")
        all_cameras_config = settings.CAMERA_CONF

    camera_cluster = CameraCluster(all_cameras_config)

    model = YOLO(settings.YOLO_PATH)
    results = model(camera_cluster.images, conf=0.3, save=False)

    states = camera_cluster.get_parking_states_by_sectors(results)

    ParkingState.objects.bulk_create(states)

