from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),
    path('chat/', views.chat_view, name='chat'),
    path('chat/audio/', views.chat_audio_view, name='chat_audio'),
    path('chat/tts/<int:log_id>/', views.chat_tts_view, name='chat_tts'),
    path('knowledge/', views.knowledge_view, name='knowledge'),
    path('conversations/', views.conversations_view, name='conversations'),
    path('conversations/<str:conv_id>/', views.conversations_view, name='conversation_detail'),
]
