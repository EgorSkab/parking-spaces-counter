"""
Django settings for API service (port 8080).
"""
from .settings import *
import os

# Override ROOT_URLCONF for API service
ROOT_URLCONF = 'parking_services.urls_api'

# Enable debug mode for development
DEBUG = True

