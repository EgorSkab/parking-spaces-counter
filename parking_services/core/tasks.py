import os
import json
from pathlib import Path
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from parking_services.core.models import ParkingState, ParkingSection
from parking_services.core.vision.camera import CameraCluster

from ultralytics import YOLO


def get_sections_conf_path():
    """Get the path to sections.conf file."""
    # In Docker environment, always use /app/sections.conf
    if str(settings.BASE_DIR) == '/app':
        return '/app/sections.conf'

    # For development, use project root
    return os.path.join(settings.BASE_DIR.parent, 'sections.conf')


def load_camera_config_from_sections():
    """Load camera configuration from sections.conf file."""
    sections_conf_path = get_sections_conf_path()

    if not os.path.exists(sections_conf_path):
        raise ImproperlyConfigured(f"sections.conf file not found at {sections_conf_path}. Please create it using the graphical editor.")

    try:
        with open(sections_conf_path, 'r') as f:
            config = json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        raise ImproperlyConfigured(f"Error reading sections.conf: {e}")

    sections_data = config.get('sections', [])
    if not sections_data:
        raise ImproperlyConfigured("No sections found in sections.conf")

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

