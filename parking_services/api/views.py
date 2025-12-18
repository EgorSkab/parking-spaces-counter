from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(['GET'])
@permission_classes([AllowAny])
def api_root(request):
    """
    Root endpoint for API.
    Returns information about available API endpoints.
    """
    return Response({
        'message': 'Parking Services API',
        'version': '1.0',
        'endpoints': {
            'v1': {
                'parking_section': '/api/v1/parking_section/',
                'parking_state': '/api/v1/parking_state/',
            }
        },
        'documentation': {
            'parking_section': 'POST /api/v1/parking_section/ - Create or update parking sections',
            'parking_state': 'GET /api/v1/parking_state/ - Get current parking states',
        }
    })
