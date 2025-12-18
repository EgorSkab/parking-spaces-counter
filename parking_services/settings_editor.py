"""
Django settings for editor service (port 80).
"""
from .settings import *
import os

# Override ROOT_URLCONF for editor service
ROOT_URLCONF = 'parking_services.urls_editor'

