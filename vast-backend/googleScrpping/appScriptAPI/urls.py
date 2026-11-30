from django.urls import path
from . import views
from .TTSAddon import TextToSpeechAddonView, FileDataCreateAPIView, FileDataListAPIView

urlpatterns = [
    path('text-to-speech/', views.TextToSpeechView.as_view(), name='text_to_speech'),
    path('speech-to-text/', views.SpeechToTextView.as_view(), name='speech_to_text'),
    path('url-speech-to-text/', views.URLSpeechToTextView.as_view(), name='url_speech_to_text'),

    path('video-speech-to-text/', views.VideoSpeechToTextView.as_view(), name='video_speech_to_text'),
    path('video-to-video/', views.VideoToVideoView.as_view(), name='video-to-video'),
    #path('list_files_and_folders/', views.list_files_and_folders, name='list_files_and_folders'),
    path('tts-addon/', TextToSpeechAddonView.as_view(), name='tts_addon'),

    path('api/filedata/', FileDataListAPIView.as_view(), name='filedata-list'),  # Endpoint to list file data
    path('api/filedata/create/', FileDataCreateAPIView.as_view(), name='filedata-create'),
]
