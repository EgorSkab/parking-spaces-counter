from django.urls import path
from parking_services.core import views

urlpatterns = [
    path('', views.graphical_editor, name='graphical_editor'),
    path('editor/', views.graphical_editor, name='graphical_editor'),
    path('sections/', views.parking_sections_list, name='parking_sections_list'),
    path('sections/create/', views.parking_section_create, name='parking_section_create'),
    path('sections/<str:name>/edit/', views.parking_section_edit, name='parking_section_edit'),
    path('sections/<str:name>/delete/', views.parking_section_delete, name='parking_section_delete'),
    path('api/video-frame/', views.capture_video_frame, name='capture_video_frame'),
    path('api/save-sections/', views.save_sections_config, name='save_sections_config'),
]

