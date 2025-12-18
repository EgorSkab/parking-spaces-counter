"""
URL configuration for API service (port 8080).
Only serves API endpoints.
"""
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('parking_services.api.urls')),
]

