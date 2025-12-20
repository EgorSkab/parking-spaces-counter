import json
from typing import Any

import cv2
from django.utils import timezone
from sympy import Point, Polygon
from ultralytics import YOLO
from PIL import Image

from parking_services.core.models import ParkingSection, ParkingState


def iterable_to_polygon(tuple_polygon):
    points = [Point(point[0], point[1]) for point in tuple_polygon]
    return Polygon(*points)


class Sector:
    def __init__(self, name: str, polygon: list[list[int]], db_obj: ParkingSection, **kwargs) -> None:
        self.name = name
        self.points = [(point[0], point[1]) for point in polygon]
        self.polygon = iterable_to_polygon(polygon)
        self.db_obj = db_obj
        self.car_count = 0


class Camera:

    def __init__(self, connection: str, sections: list[dict[str, Any]]) -> None:
        self.connection = connection
        self.sections = [Sector(**section_data) for section_data in sections]
        self.frame_image = None
        self.total_car_count = 0

    @property
    def image(self) -> Image:
        cap = cv2.VideoCapture(self.connection)

        if cap.isOpened():
            # Try multiple times to get a valid frame (skip corrupted HEVC frames)
            max_attempts = 10
            for attempt in range(max_attempts):
                ret, frame = cap.read()

                if ret and frame is not None and frame.size > 0 and frame.shape[0] > 0 and frame.shape[1] > 0:
                    # Additional validation: check if frame has reasonable content
                    # Skip frames that are mostly gray/black (common with HEVC corruption)
                    if self._is_frame_valid(frame):
                        try:
                            # Convert BGR to RGB
                            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                            # Create PIL Image
                            self.frame_image = Image.fromarray(frame, "RGB")
                            cap.release()
                            return self.frame_image
                        except Exception as e:
                            print(f"Frame conversion error: {e}")
                            continue
                    else:
                        print(f"Frame {attempt + 1} appears corrupted, trying next frame...")
                        continue

            cap.release()

        # If camera fails or all frames are corrupted, create a test pattern image
        print("Camera capture failed or all frames corrupted, creating test pattern")
        self.frame_image = self._create_test_pattern()
        return self.frame_image

    def _is_frame_valid(self, frame):
        """Check if frame appears to be valid (not corrupted)"""
        try:
            # Check basic properties
            if len(frame.shape) != 3 or frame.shape[2] != 3:
                return False

            # Check dimensions are reasonable
            h, w = frame.shape[:2]
            if h < 100 or w < 100 or h > 5000 or w > 5000:
                return False

            # For now, be less strict - just check it's not completely uniform
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            min_val, max_val, _, _ = cv2.minMaxLoc(gray)

            # If completely uniform (min == max), it's likely corrupted
            if min_val == max_val:
                return False

            return True
        except:
            return False

    def _create_test_pattern(self):
        """Create a test pattern image when camera fails"""
        # Create a simple gradient pattern
        img = Image.new('RGB', (640, 480), color=(80, 80, 120))

        # Add some simple pattern using pixel manipulation
        pixels = img.load()
        for x in range(640):
            for y in range(480):
                if (x // 50 + y // 50) % 2 == 0:
                    pixels[x, y] = (120, 120, 160)

        return img



    def show_sections(self) -> None:
        draw = ImageDraw.Draw(self.frame_image)
        for section in self.sections:
            draw.polygon(section.points)
        self.frame_image.show()

    def divide_by_sectors(self, result):
        self.total_car_count = 0
        for section in self.sections:
            section.car_count = 0

        for box in result.boxes:
            if int(box.cls[0]) != 2:
                continue
            self.total_car_count += 1
            coords = box.xyxy.tolist()[0]
            center = Point((coords[0] + coords[2]) / 2,
                           (coords[1] + coords[3]) / 2)
            for section in self.sections:
                if section.polygon.encloses(center):
                    section.car_count += 1
        print('Total count:', self.total_car_count)
        results = []
        for section in self.sections:
            results.append(
                ParkingState(
                    section=section.db_obj,
                    free_places=section.db_obj.capacity - section.car_count
                )
            )
        return results


class CameraCluster:
    def __init__(self, all_cameras_config: dict):
        section_name_mapping = {section.name: section for section in ParkingSection.objects.all()}
        self.cameras = []

        for camera_data in all_cameras_config["cameras"]:
            for section in camera_data["sections"]:
                section["db_obj"] = section_name_mapping[section["name"]]
            self.cameras.append(Camera(**camera_data))

    @property
    def images(self) -> list[Image]:
        self.created_photo_at = timezone.now()
        return [camera.image for camera in self.cameras]

    def get_parking_states_by_sectors(self, results) -> list[ParkingState]:
        result = []
        for camera, vision_result in zip(self.cameras, results):
            result.extend(camera.divide_by_sectors(vision_result))

        return result

