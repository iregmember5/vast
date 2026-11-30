from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.http import HttpResponse
import moviepy.editor as mp
import io
import speech_recognition as sr
import requests
import subprocess
from .serializers import  URLSpeechToTextSerializer,VideoSpeechToTextSerializer


class URLSpeechToTextView(APIView):
    def post(self, request):
        serializer = URLSpeechToTextSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        audio_url = serializer.validated_data.get('audio_url')

        if not audio_url:
            return Response({"error": "Audio URL field is required."}, status=status.HTTP_400_BAD_REQUEST)

        # Download the audio file from the URL
        audio_file = "audio.mp3"  # Temporarily store downloaded audio file
        try:
            download_audio(audio_url, audio_file)
        except Exception as e:
            return Response({"error": "Error downloading audio file."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        # Convert audio file to WAV format
        wav_file = "output.wav"  # Output WAV file path
        try:
            convert_audio_to_wav(audio_file, wav_file)
        except Exception as e:
            return Response({"error": "Error converting audio to WAV format."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        # Perform speech recognition
        try:
            text = speech_to_text(wav_file)
        except Exception as e:
            return Response({"error": "Error performing speech recognition."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        # Return the recognized text in the response
        return Response({'text': text})

def download_audio(url, output_file):
    # Download the audio file from the URL
    try:
        response = requests.get(url)
        response.raise_for_status()  # Raise an exception for any HTTP error
        with open(output_file, "wb") as file:
            file.write(response.content)
        print("Audio file downloaded successfully.")
    except Exception as e:
        raise Exception("Error downloading audio file.")

def convert_audio_to_wav(input_file, wav_file):
    # FFmpeg command to convert audio to WAV
    command = ["ffmpeg", "-i", input_file, "-ac", "1", "-ar", "16000", "-y", wav_file]

    # Run FFmpeg command
    try:
        subprocess.run(command, check=True)
        print("Audio file converted to WAV format successfully.")
    except subprocess.CalledProcessError as e:
        raise Exception("Error converting audio to WAV format.")

def speech_to_text(wav_file):
    # Initialize the recognizer
    recognizer = sr.Recognizer()

    # Load the audio file
    with sr.AudioFile(wav_file) as source:
        audio = recognizer.record(source)  # Read the entire audio file
        
        try:
            # Recognize speech using Google Web Speech API
            text = recognizer.recognize_google(audio, language="en-US")
            print("You said:", text)
            return text
            
        except sr.UnknownValueError:
            print("Sorry, could not understand audio.")
            raise Exception("Speech recognition failed: Unknown value.")
        except sr.RequestError as e:
            print("Could not request results; {0}".format(e))
            raise Exception("Speech recognition failed: Request error.")



class VideoSpeechToTextView(APIView):
    def post(self, request):
        serializer = VideoSpeechToTextSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        video_file = serializer.validated_data.get('video_file')

        if not video_file:
            return Response({"error": "Video file is required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            # Extract audio from the video
            audio_path = "output_audio.wav"  # Output audio file path
            extract_audio(video_file, audio_path)

            # Get user input for language selection
            language = serializer.validated_data.get('language', 'en-US')

            # Convert audio to text
            text = convert_audio_to_text(audio_path, language=language)

            # Return the extracted text in the response
            return Response({'text': text})

        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

def extract_audio(video_path, audio_path):
    # Load the video file
    video_clip = mp.VideoFileClip(video_path)

    # Extract audio from the video
    audio_clip = video_clip.audio

    # Save the extracted audio to a file
    audio_clip.write_audiofile(audio_path)

def convert_audio_to_text(audio_path, language="en-US"):
    # Initialize the recognizer
    recognizer = sr.Recognizer()

    # Load the audio file
    with sr.AudioFile(audio_path) as source:
        # Record the audio data
        audio_data = recognizer.record(source)

    # Convert audio to text
    text = recognizer.recognize_google(audio_data, language=language)

    return text





