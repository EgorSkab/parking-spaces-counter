from rest_framework.routers import DefaultRouter

from parking_services.api.v1.views.parking_section import ParkingSectionViewSet
from parking_services.api.v1.views.parking_state import ParkingStateViewSet

router = DefaultRouter(trailing_slash=True)
router.register('parking_section', ParkingSectionViewSet, basename='parking_section')
router.register('parking_state', ParkingStateViewSet, basename='parking_state')

urlpatterns = router.urls

