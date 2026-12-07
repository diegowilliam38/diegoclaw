from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('', views.dashboard_view, name='dashboard'),
    path('chat/', views.chat_view, name='chat'),
    path('chat/audio/', views.chat_audio_view, name='chat_audio'),
    path('chat/tts/<int:log_id>/', views.chat_tts_view, name='chat_tts'),
    path('chat/clear/', views.chat_clear_view, name='chat_clear'),
    path('knowledge/', views.knowledge_view, name='knowledge'),
    path('knowledge/resolve/', views.resolve_gap_view, name='resolve_gap'),
    path('conversations/', views.conversations_view, name='conversations'),
    path('conversations/<str:conv_id>/', views.conversations_view, name='conversation_detail'),
]
