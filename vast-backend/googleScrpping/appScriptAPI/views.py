import re
import subprocess
import tempfile
import json
from django.core.files.storage import default_storage
import requests
from django.core.files.base import ContentFile
from moviepy.editor import VideoFileClip
import logging
#from django.conf import settings
from django.core.files.storage import default_storage
import os
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from gtts import gTTS
import wave
from langdetect import detect
import io
import base64
from pydub import AudioSegment
import moviepy.editor as mp
import speech_recognition as sr
from .serializers import TextToSpeechSerializer ,MP3FileSerializer,  URLSpeechToTextSerializer ,VideoSpeechToTextSerializer, VideoToVideoSerializer
from django.http import HttpResponse, JsonResponse
import ffmpeg



logger = logging.getLogger(__name__)

class TextToSpeechView(APIView):
    serializer_class = TextToSpeechSerializer

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)

        text = serializer.validated_data['text']
        language = serializer.validated_data.get('language', 'en')  # Default to English

        # Text-to-Speech (TTS) with error handling
        try:
            tts = gTTS(text=text, lang=language)

            # Create in-memory buffer for TTS data
            mp3_data = io.BytesIO()
            tts.write_to_fp(mp3_data)
            mp3_data.seek(0)

            # Return the generated MP3 data in the response
            response = HttpResponse(mp3_data.getvalue(), content_type='application/octet-stream')
            response['Content-Disposition'] = 'attachment; filename="output.mp3"'
            return response

        except ValueError as e:
            error_message = f"Invalid language code: {language}"
            print(error_message)
            return Response({"error": error_message}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            error_message = f"Error during text-to-speech conversion: {e}"
            print(error_message)
            return Response({"error": error_message}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
#DONE#############################################################################################################################################################################################################################




class SpeechToTextView(APIView):
    serializer_class = MP3FileSerializer

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid():
            audio_file = serializer.validated_data['mp3_file']
            language = serializer.validated_data.get('language', 'en')  # Default to English if not provided

            # Transcribe audio to text
            text = speech_to_text2(audio_file, language)

            # Return the transcribed text
            return Response({'text': text}, status=status.HTTP_200_OK)
        else:
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

def speech_to_text2(audio_file, language):
    recognizer = sr.Recognizer()
    try:
        # Determine the file extension
        file_extension = audio_file.name.split('.')[-1].lower()

        # Convert the audio file to WAV format if necessary
        if file_extension in ['mp3', 'ogg', 'flac', 'aac', 'm4a', 'gsm']:
            audio_segment = convert_to_wav(audio_file, file_extension)
            wav_io = io.BytesIO()
            audio_segment.export(wav_io, format="wav")
            wav_io.seek(0)

            # Recognize speech from WAV data
            with sr.AudioFile(wav_io) as source:
                audio_data = recognizer.record(source)
        elif file_extension == 'wav':
            # Recognize speech from WAV data directly
            audio_file.seek(0)  # Ensure we're at the start of the file
            with sr.AudioFile(audio_file) as source:
                audio_data = recognizer.record(source)
        else:
            return "Unsupported audio format. Please upload MP3, WAV, OGG, FLAC, AAC, M4A, or GSM file."

        # Recognize speech using the specified language
        text = recognizer.recognize_google(audio_data, language=language)
        return text
    except sr.UnknownValueError:
        return "Speech Recognition could not understand the audio"
    except sr.RequestError as e:
        return f"Could not request results from the Speech Recognition service; {e}"
    except Exception as e:
        return f"Error: {e}"

def convert_to_wav(audio_file, file_extension):
    """Convert different audio formats to WAV using pydub."""
    try:
        if file_extension == 'mp3':
            return AudioSegment.from_mp3(io.BytesIO(audio_file.read()))
        elif file_extension == 'ogg':
            return AudioSegment.from_ogg(io.BytesIO(audio_file.read()))
        elif file_extension == 'flac':
            return AudioSegment.from_file(io.BytesIO(audio_file.read()), format="flac")
        elif file_extension == 'aac':
            return AudioSegment.from_file(io.BytesIO(audio_file.read()), format="aac")
        elif file_extension == 'm4a':
            return AudioSegment.from_file(io.BytesIO(audio_file.read()), format="m4a")
        elif file_extension == 'gsm':
            return AudioSegment.from_file(io.BytesIO(audio_file.read()), format="gsm")
        else:
            raise ValueError(f"Unsupported file extension: {file_extension}")
    except Exception as e:
        raise Exception(f"Error converting audio: {e}")







#Done###############################################################################################################################################################################################################################

class URLSpeechToTextView(APIView):
    serializer_class = URLSpeechToTextSerializer

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)

        audio_url = serializer.validated_data.get('audio_url')
        language = serializer.validated_data.get('language', 'en-US')

        try:
            # Download the audio from the URL (handles both generic and Google Drive links)
            audio_content = download_audio_from_url(audio_url)
        except Exception as e:
            error_message = f"Error downloading audio from URL: {e}"
            logger.error(error_message)
            return Response({"error": error_message}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        try:
            # Convert the audio to WAV format
            wav_content = convert_audio_to_wav(audio_content)
        except Exception as e:
            error_message = f"Error converting audio to WAV: {e}"
            logger.error(error_message)
            return Response({"error": error_message}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        try:
            # Perform speech-to-text recognition
            recognized_text = speech_to_text(wav_content, language=language)
        except Exception as e:
            error_message = f"Error performing speech recognition: {e}"
            logger.error(error_message)
            return Response({"error": error_message}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        try:
            # Save the recognized text to a file in storage
            file_path = default_storage.save('recognized_text.txt', io.BytesIO(recognized_text.encode()))
        except Exception as e:
            error_message = f"Error storing recognized text: {e}"
            logger.error(error_message)
            return Response({"error": error_message}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        return Response({'text': recognized_text})


def download_audio_from_url(url):
    # Determine download URL based on the source
    if "drive.google.com" in url:
        file_id = extract_google_drive_id(url)
        download_url = f"https://drive.google.com/uc?export=download&id={file_id}"
    else:
        download_url = url

    # Set headers to mimic a browser request
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Referer": "https://drive.google.com/",
        "Accept": "application/json, text/javascript, */*; q=0.01",
    }

    try:
        response = requests.get(download_url, headers=headers)
        response.raise_for_status()  # Raise an exception for non-2xx status codes
        return response.content
    except requests.exceptions.HTTPError as err:
        raise Exception(f"Error downloading audio: {err}")
    except Exception as err:
        raise Exception(f"An unexpected error occurred: {err}")

# Extract file ID from Google Drive link
def extract_google_drive_id(drive_url):
    match = re.search(r"[-\w]{25,}", drive_url)
    if match:
        return match.group(0)
    else:
        raise ValueError("Invalid Google Drive URL")

# Convert audio to WAV format
def convert_audio_to_wav(mp3_content):
    try:
        # Adding ffmpeg parameters for longer analyzeduration and probesize
        mp3_audio = AudioSegment.from_file(io.BytesIO(mp3_content), format="mp3", parameters=["-analyzeduration", "1000000", "-probesize", "1000000"])
        wav_io = io.BytesIO()
        mp3_audio.export(wav_io, format="wav")
        return wav_io.getvalue()
    except Exception as e:
        raise Exception(f"Error converting audio to WAV: {e}")

# Perform speech-to-text conversion
def speech_to_text(wav_content, language="en-US"):
    recognizer = sr.Recognizer()
    with sr.AudioFile(io.BytesIO(wav_content)) as source:
        audio_data = recognizer.record(source)
    try:
        recognized_text = recognizer.recognize_google(audio_data, language=language)
        return recognized_text
    except sr.UnknownValueError:
        return "Speech recognition could not understand the audio"
    except sr.RequestError as e:
        raise Exception(f"Speech recognition service error: {e}")
#Done##############################################################################################################################################################################################################################




class VideoSpeechToTextView(APIView):
    serializer_class = VideoSpeechToTextSerializer

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)

        video_file = serializer.validated_data.get("video_file")
        language = serializer.validated_data.get("language", "en-US")

        if not video_file:
            return Response({"error": "Video file is required"}, status=400)

        try:
            # ------------------------------
            # SAVE VIDEO LOCALLY IN /tmp
            # ------------------------------
            video_path = f"/tmp/{video_file.name}"

            with open(video_path, "wb") as f:
                for chunk in video_file.chunks():
                    f.write(chunk)

            # ------------------------------
            # EXTRACT AUDIO FROM VIDEO
            # ------------------------------
            audio_path = f"/tmp/{video_file.name}.wav"
            extract_audio_local(video_path, audio_path)

            # ------------------------------
            # CONVERT AUDIO TO TEXT
            # ------------------------------
            text = convert_audio_to_text_local(audio_path, language)

            # ------------------------------
            # CLEAN UP TEMP FILES
            # ------------------------------
            if os.path.exists(video_path):
                os.remove(video_path)

            if os.path.exists(audio_path):
                os.remove(audio_path)

            return Response({"text": text}, status=200)

        except Exception as e:
            return Response({"error": str(e)}, status=500)



def extract_audio_local(video_path, audio_path):
    video_clip = VideoFileClip(video_path)

    audio = video_clip.audio
    audio.write_audiofile(audio_path)

    audio.close()
    video_clip.close()


def convert_audio_to_text_local(audio_path, language="en-US"):
    try:
        recognizer = sr.Recognizer()

        with sr.AudioFile(audio_path) as source:
            audio_data = recognizer.record(source)

        text = recognizer.recognize_google(audio_data, language=language)
        return text

    except sr.UnknownValueError:
        return "Could not understand the audio"
    except sr.RequestError:
        return "Google Speech service unavailable"







#Done#######################################################################################################################################################################################################################




class VideoToVideoView(APIView):
    serializer_class = VideoToVideoSerializer

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)

        video_file = serializer.validated_data.get('video_file')
        start_time_seconds = serializer.validated_data.get('start_time_seconds')
        end_time_seconds = serializer.validated_data.get('end_time_seconds')
        language = serializer.validated_data.get('language', 'en-US')
        extract_video = serializer.validated_data.get('extract_video', False)
        transcribe_text = serializer.validated_data.get('transcribe_text', False)

        if not video_file:
            return Response({"error": "Video file is required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            video_file_name = f'temp_video_{video_file.name}'
            video_file_path = default_storage.save(video_file_name, ContentFile(video_file.read()))

            video_content = None
            text = None

            if extract_video:
                output_clip_path = f'extracted_{video_file_name}'
                video_content = self.extract_clip(video_file_path, start_time_seconds, end_time_seconds, output_clip_path)
                response = HttpResponse(video_content, content_type='video/mp4')
                response['Content-Disposition'] = f'attachment; filename="{output_clip_path}.mp4"'
                default_storage.delete(video_file_path)
                return response

            if transcribe_text:
                text = self.extract_and_transcribe(video_file_path, start_time_seconds, end_time_seconds, language=language)

            default_storage.delete(video_file_path)

            return JsonResponse({"transcribed_text": text})

        except Exception as e:
            logging.error(f"Error occurred: {e}")
            return JsonResponse({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def extract_clip(self, video_file_path, start_time_seconds, end_time_seconds, output_path):
        try:
            with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as temp_video_file:
                temp_video_path = temp_video_file.name
                with default_storage.open(video_file_path, 'rb') as video_file:
                    temp_video_file.write(video_file.read())

            with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as temp_output_file:
                temp_output_path = temp_output_file.name

            command = [
                'ffmpeg',
                '-i', temp_video_path,
                '-ss', str(start_time_seconds),
                '-to', str(end_time_seconds),
                '-c', 'copy',
                '-y',  # This flag forces overwrite without prompting
                temp_output_path
            ]
            result = subprocess.run(command, capture_output=True)

            if result.returncode != 0:
                logging.error(f"FFMPEG error: {result.stderr.decode('utf-8')}")
                raise Exception(f"FFMPEG error: {result.stderr.decode('utf-8')}")

            with open(temp_output_path, 'rb') as temp_output_file:
                output_data = temp_output_file.read()

            os.remove(temp_video_path)
            os.remove(temp_output_path)

            return output_data

        except Exception as e:
            logging.error(f"Error occurred during extraction: {e}")
            raise e

    def extract_and_transcribe(self, video_file_path, start_time_seconds, end_time_seconds, language="en-US"):
        temp_video_path = '/tmp/temp_video.mp4'
        temp_audio_path = '/tmp/temp_audio.wav'
        try:
            with open(temp_video_path, 'wb') as temp_file:
                with default_storage.open(video_file_path, 'rb') as video_file:
                    temp_file.write(video_file.read())

            command = [
                'ffmpeg',
                '-i', temp_video_path,
                '-ss', str(start_time_seconds),
                '-to', str(end_time_seconds),
                '-q:a', '0',
                '-map', 'a',
                '-y',  # This flag forces overwrite without prompting
                temp_audio_path
            ]
            result = subprocess.run(command, capture_output=True)

            if result.returncode != 0:
                logging.error(f"FFMPEG error: {result.stderr.decode('utf-8')}")
                raise Exception(f"FFMPEG error: {result.stderr.decode('utf-8')}")

            text = self.speech_to_text(temp_audio_path, language)

            os.remove(temp_video_path)
            os.remove(temp_audio_path)
            return text

        except Exception as e:
            logging.error(f"Error occurred during transcription: {e}")
            raise e

    def speech_to_text(self, audio_path, language="en-US"):
        try:
            recognizer = sr.Recognizer()
            with sr.AudioFile(audio_path) as source:
                audio_data = recognizer.record(source)
            text = recognizer.recognize_google(audio_data, language=language)
            return text
        except Exception as e:
            logging.error(f"Error occurred during speech-to-text: {e}")
            raise e
