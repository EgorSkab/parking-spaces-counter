from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
import json
import os
from pathlib import Path
from parking_services.core.models import ParkingSection

# Try to import CameraCluster, but handle if cv2 is not available
def _check_camera_available():
    """Check if camera module is available."""
    try:
        from parking_services.core.vision.camera import CameraCluster
        return True, CameraCluster
    except ImportError as e:
        print("could not import CameraCluster:", e)
        return False, None

# Check at module load time
CAMERA_AVAILABLE, CameraCluster = _check_camera_available()


def parking_sections_list(request):
    """List all parking sections."""
    sections = ParkingSection.objects.all().order_by('name')
    return render(request, 'core/parking_sections_list.html', {
        'sections': sections
    })


def parking_section_create(request):
    """Create a new parking section."""
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        verbose_name = request.POST.get('verbose_name', '').strip()
        capacity = request.POST.get('capacity', '0')
        
        if not name:
            messages.error(request, 'Name is required.')
            return render(request, 'core/parking_section_form.html', {
                'action': 'Create',
                'section': None
            })
        
        try:
            capacity = int(capacity)
            if capacity < 0:
                raise ValueError("Capacity must be non-negative")
        except ValueError:
            messages.error(request, 'Capacity must be a valid non-negative number.')
            return render(request, 'core/parking_section_form.html', {
                'action': 'Create',
                'section': None
            })
        
        if ParkingSection.objects.filter(name=name).exists():
            messages.error(request, f'A parking section with name "{name}" already exists.')
            return render(request, 'core/parking_section_form.html', {
                'action': 'Create',
                'section': None
            })
        
        ParkingSection.objects.create(
            name=name,
            verbose_name=verbose_name,
            capacity=capacity
        )
        messages.success(request, f'Parking section "{name}" created successfully.')
        return redirect('parking_sections_list')
    
    return render(request, 'core/parking_section_form.html', {
        'action': 'Create',
        'section': None
    })


def parking_section_edit(request, name):
    """Edit an existing parking section."""
    section = get_object_or_404(ParkingSection, name=name)
    
    if request.method == 'POST':
        verbose_name = request.POST.get('verbose_name', '').strip()
        capacity = request.POST.get('capacity', '0')
        
        try:
            capacity = int(capacity)
            if capacity < 0:
                raise ValueError("Capacity must be non-negative")
        except ValueError:
            messages.error(request, 'Capacity must be a valid non-negative number.')
            return render(request, 'core/parking_section_form.html', {
                'action': 'Edit',
                'section': section
            })
        
        section.verbose_name = verbose_name
        section.capacity = capacity
        section.save()
        messages.success(request, f'Parking section "{name}" updated successfully.')
        return redirect('parking_sections_list')
    
    return render(request, 'core/parking_section_form.html', {
        'action': 'Edit',
        'section': section
    })


@require_http_methods(["POST"])
def parking_section_delete(request, name):
    """Delete a parking section."""
    section = get_object_or_404(ParkingSection, name=name)
    section_name = section.name
    section.delete()
    messages.success(request, f'Parking section "{section_name}" deleted successfully.')
    return redirect('parking_sections_list')


def graphical_editor(request):
    """Graphical editor for managing parking sections with video feed."""
    camera_conf = settings.CAMERA_CONF
    sections = ParkingSection.objects.all().order_by('name')
    
    # Load existing sections.conf if it exists
    sections_conf_path = get_sections_conf_path()
    sections_data = []

    if os.path.exists(sections_conf_path):
        try:
            with open(sections_conf_path, 'r') as f:
                saved_config = json.load(f)
                sections_data = saved_config.get('sections', [])
        except:
            pass

    # Create initial sections.conf if it doesn't exist or is empty
    if not sections_data:
        try:
            from parking_services.core.tasks import _create_initial_sections_conf
            _create_initial_sections_conf(sections_conf_path)
            # Reload the created config
            with open(sections_conf_path, 'r') as f:
                saved_config = json.load(f)
                sections_data = saved_config.get('sections', [])
        except Exception as e:
            print(f"Could not create initial sections.conf: {e}")

    # Merge with camera config if sections.conf still doesn't have data
    if not sections_data:
        for camera in camera_conf.get('cameras', []):
            for section_config in camera.get('sections', []):
                section_name = section_config.get('name')
                try:
                    db_section = ParkingSection.objects.get(name=section_name)
                    sections_data.append({
                        'name': section_name,
                        'verbose_name': db_section.verbose_name,
                        'capacity': db_section.capacity,
                        'polygon': section_config.get('polygon', []),
                        'camera_index': 0
                    })
                except ParkingSection.DoesNotExist:
                    pass
    
    # Convert camera_conf to serializable format
    serializable_camera_conf = {
        'cameras': []
    }
    if 'cameras' in camera_conf:
        for camera in camera_conf['cameras']:
            camera_data = {
                'connection': camera.get('connection', ''),
                'sections': []
            }
            for section in camera.get('sections', []):
                section_data = {
                    'name': section.get('name', ''),
                    'polygon': section.get('polygon', [])
                }
                # Handle case where section might be a ParkingSection object
                if hasattr(section, 'name'):
                    section_data['name'] = section.name
                    section_data['polygon'] = section.polygon if hasattr(section, 'polygon') else []
                camera_data['sections'].append(section_data)
            serializable_camera_conf['cameras'].append(camera_data)

    return render(request, 'core/graphical_editor.html', {
        'camera_conf': json.dumps(serializable_camera_conf),
        'sections': sections,
        'sections_data': json.dumps(sections_data)
    })


def capture_video_frame(request):
    """Capture and return current video frame from camera."""
    # Re-check camera availability in case it was installed after module load
    available, CameraClusterClass = _check_camera_available()
    if not available:
        return JsonResponse({'error': 'Camera module not available (cv2 not installed)'}, status=500)
    
    try:
        camera_cluster = CameraClusterClass(settings.CAMERA_CONF)
        images = camera_cluster.images
        
        if not images:
            return JsonResponse({'error': 'No camera images available'}, status=500)
        
        # Convert PIL Image to base64
        import base64
        from io import BytesIO
        
        img = images[0]  # Get first camera image
        buffer = BytesIO()
        img.save(buffer, format='JPEG', quality=85)
        img_str = base64.b64encode(buffer.getvalue()).decode()
        
        return JsonResponse({
            'image': f'data:image/jpeg;base64,{img_str}',
            'width': img.width,
            'height': img.height
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
def save_sections_config(request):
    """Save sections configuration to sections.conf file."""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    try:
        data = json.loads(request.body)
        sections_data = data.get('sections', [])
        
        if not sections_data:
            return JsonResponse({'error': 'sections data is required'}, status=400)
        
        # Get sections.conf path
        sections_conf_path = get_sections_conf_path()
        
        # Prepare config structure
        config = {
            'sections': sections_data
        }
        
        # Write to sections.conf
        with open(sections_conf_path, 'w') as f:
            json.dump(config, f, indent=2)
        
        # Also update database sections
        for section_data in sections_data:
            section_name = section_data.get('name')
            verbose_name = section_data.get('verbose_name', '')
            capacity = section_data.get('capacity', 0)
            
            if section_name:
                ParkingSection.objects.update_or_create(
                    name=section_name,
                    defaults={
                        'verbose_name': verbose_name,
                        'capacity': capacity
                    }
                )
        
        return JsonResponse({'success': True, 'message': 'Configuration saved to sections.conf'})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def get_sections_conf_path():
    """Get the path to sections.conf file."""
    # In Docker environment, always use /app/sections.conf
    if settings.BASE_DIR == Path('/app'):
        return '/app/sections.conf'

    # For development, use project root
    return os.path.join(settings.BASE_DIR.parent, 'sections.conf')
