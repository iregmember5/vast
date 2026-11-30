from .models import FileData
from rest_framework import serializers

class TextToSpeechSerializer(serializers.Serializer):
    text = serializers.CharField(max_length=3000)
    language = serializers.CharField(max_length=10, default='en-US')

class MP3FileSerializer(serializers.Serializer):
    mp3_file = serializers.FileField()
    language = serializers.CharField(max_length=10, default='en-US')


class URLSpeechToTextSerializer(serializers.Serializer):
    audio_url = serializers.URLField(max_length=200)
    language = serializers.CharField(max_length=10, required=False, default='en-US')

class VideoSpeechToTextSerializer(serializers.Serializer):
    video_file = serializers.FileField()
    language = serializers.CharField(max_length=10, required=False, default='en-US')


class VideoToVideoSerializer(serializers.Serializer):
    video_file = serializers.FileField()
    start_time_seconds = serializers.FloatField()
    end_time_seconds = serializers.FloatField()
    language = serializers.CharField(default='en-US')
    extract_video = serializers.BooleanField(default=False)
    transcribe_text = serializers.BooleanField(default=False)



class TextToSpeechAddonSerializer(serializers.Serializer):
    text = serializers.CharField(max_length=3000, required=False, help_text="Text to be converted to speech.")
    file = serializers.FileField(required=False, help_text="Upload a file containing text (PDF, DOCX, XLSX, PPTX, TXT, MD, EPUB).")
    language = serializers.CharField(max_length=5, default='en', help_text="Language for the speech synthesis, e.g., 'en' for English.")
    speed = serializers.FloatField(required=False, default=1.0, help_text="Speed of speech (1.0 = normal).")

    # Audio effects as boolean fields
    fade_in_out = serializers.BooleanField(required=False, default=False, help_text="Apply fade in/out effect.")
    volume_increase = serializers.BooleanField(required=False, default=False, help_text="Increase volume.")
    volume_decrease = serializers.BooleanField(required=False, default=False, help_text="Decrease volume.")
    reverse = serializers.BooleanField(required=False, default=False, help_text="Reverse audio.")
    pitch_shift = serializers.BooleanField(required=False, default=False, help_text="Apply pitch shift effect.")
    loop = serializers.BooleanField(required=False, default=False, help_text="Loop the audio.")
    pan = serializers.BooleanField(required=False, default=False, help_text="Pan the audio.")
    low_pass = serializers.BooleanField(required=False, default=False, help_text="Apply low-pass filter.")
    high_pass = serializers.BooleanField(required=False, default=False, help_text="Apply high-pass filter.")
    compress = serializers.BooleanField(required=False, default=False, help_text="Apply compression.")
    normalize = serializers.BooleanField(required=False, default=False, help_text="Normalize audio.")
    distortion = serializers.BooleanField(required=False, default=False, help_text="Apply distortion effect.")
    echo = serializers.BooleanField(required=False, default=False, help_text="Add echo effect.")

    # Additional effect parameters
    pitch_shift_amount = serializers.IntegerField(required=False, help_text="Number of semitones to shift the pitch.", default=0)
    echo_delay = serializers.IntegerField(required=False, help_text="Delay time for echo in ms.", default=300)
    pan_value = serializers.FloatField(required=False, help_text="Pan value between -1.0 (left) and 1.0 (right).", default=0)



class FileDataSerializer(serializers.ModelSerializer):
    class Meta:
        model = FileData
        fields = [
            'id',
            'email', 
            'language', 
            'speed', 
            'effects', 
            'file', 
            'file_name', 
            'file_type', 
            'text_input', 
            'docs_value',
            'audio_file',  # Add the audio_file field
            'date',         # Add the date field
            'time'          # Add the time field
        ]
