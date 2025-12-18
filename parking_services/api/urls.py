from django.urls import path, include

from parking_services.api.views import api_root

urlpatterns = [
    path('', api_root, name='api-root'),
    path('v1/', include('parking_services.api.v1.urls'), name='v1'),
]

