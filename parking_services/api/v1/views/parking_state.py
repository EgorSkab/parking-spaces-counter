from datetime import timedelta

from django.db.models import Max
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.viewsets import ReadOnlyModelViewSet

from parking_services.api.v1.serializers.parking_state import (
    ParkingStateSerializer
)
from parking_services.core.models import ParkingState


class ParkingStateViewSet(ReadOnlyModelViewSet):
    permission_classes = [AllowAny]  # Allow access without API key for testing
    serializer_class = ParkingStateSerializer

    def get_queryset(self):
        max_created_photo_at = \
            ParkingState.objects.aggregate(
                max_created=Max('created_photo_at'))['max_created']
        if not max_created_photo_at:
            return ParkingState.objects.all()

        return ParkingState.objects.filter(
            created_photo_at__gte=max_created_photo_at - timedelta(seconds=1),
        ).select_related('section')

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

