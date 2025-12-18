"""
URL configuration for editor service (port 80).
Only serves editor and related views.
"""
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('parking_services.core.urls')),
]

