import time
import random
import io
import tempfile
import os
from django.http import HttpResponse
import logging
from pydub import AudioSegment
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from gtts import gTTS
from ebooklib import epub
from PyPDF2 import PdfReader
from docx import Document
from openpyxl import load_workbook
from pptx import Presentation
import markdown2
import magic
import zipfile
from .models import FileData
from .serializers import TextToSpeechAddonSerializer , FileDataSerializer
logger = logging.getLogger(__name__)

class TextToSpeechAddonView(APIView):
    serializer_class = TextToSpeechAddonSerializer

    def apply_audio_effects(self, audio, effects, **kwargs):
        if effects['fade_in_out']:
            audio = audio.fade_in(3000).fade_out(3000)
        if effects['volume_increase']:
            audio = audio + 6  # Increase volume by 6 dB
        if effects['volume_decrease']:
            audio = audio - 6  # Decrease volume by 6 dB
        if effects['reverse']:
            audio = audio.reverse()  # Reverse the audio
        if effects['pitch_shift']:
            semitones = kwargs.get('pitch_shift_amount', 0)
            new_sample_rate = int(audio.frame_rate * (2.0 ** (semitones / 12.0)))
            audio = audio._spawn(audio.raw_data, overrides={'frame_rate': new_sample_rate}).set_frame_rate(audio.frame_rate)
        if effects['loop']:
            audio = audio * 3  # Loop the audio 3 times
        if effects['pan']:
            pan_value = kwargs.get('pan_value', 0)
            audio = audio.pan(pan_value)  # Pan between -1.0 (left) and 1.0 (right)
        if effects['low_pass']:
            audio = audio.low_pass_filter(3000)  # Apply a low-pass filter
        if effects['high_pass']:
            audio = audio.high_pass_filter(1000)  # Apply a high-pass filter
        if effects['compress']:
            from pydub.effects import compress_dynamic_range
            audio = compress_dynamic_range(audio)  # Apply dynamic range compression
        if effects['normalize']:
            from pydub.effects import normalize
            audio = normalize(audio)  # Normalize the audio
        if effects['distortion']:
            audio = audio + 20  # Simple overdrive for distortion effect
        if effects['echo']:
            echo_delay = kwargs.get('echo_delay', 300)
            echo = audio - 10  # Quieter echo by reducing volume
            delayed_audio = AudioSegment.silent(duration=echo_delay) + echo  # Create silence for delay, then echo
            audio = audio.overlay(delayed_audio)  # Overlay the delayed audio for echo effect

        return audio

    def generate_speech_with_retry(self, text, language, retries=5):
        for attempt in range(retries):
            try:
                tts = gTTS(text=text, lang=language)
                return tts
            except Exception as e:
                if "429" in str(e):  # Check for 429 error
                    wait_time = (2 ** attempt) * 5 + random.uniform(0, 1)  # Exponential backoff
                    logger.warning(f"Rate limit hit, retrying in {wait_time:.2f} seconds.")
                    time.sleep(wait_time)
                else:
                    raise e
        raise Exception("Exceeded maximum retries for TTS conversion.")

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)

        text = serializer.validated_data.get('text', '')
        file = serializer.validated_data.get('file', None)
        language = serializer.validated_data.get('language', 'en')
        speed = serializer.validated_data.get('speed', 1.0)

        # Check if a file is uploaded and automatically detect the file type
        if file:
            try:
                file_type = detect_file_type(file)
                if file_type == 'pdf':
                    text = extract_text_from_pdf(file)
                elif file_type == 'docx':
                    text = extract_text_from_docx(file)
                elif file_type == 'xlsx':
                    text = extract_text_from_xlsx(file)
                elif file_type == 'pptx':
                    text = extract_text_from_pptx(file)
                elif file_type == 'txt':
                    text = extract_text_from_txt(file)
                elif file_type == 'md':
                    text = extract_text_from_md(file)
                elif file_type == 'epub':
                    text = extract_text_from_epub(file)
                else:
                    return Response({"error": "Unsupported file type"}, status=status.HTTP_400_BAD_REQUEST)
            except ValueError as e:
                return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        if not text:
            return Response({"error": "No text provided or extracted"}, status=status.HTTP_400_BAD_REQUEST)

        # Gather audio effects from the serializer
        effects = {
            'fade_in_out': serializer.validated_data.get('fade_in_out', False),
            'volume_increase': serializer.validated_data.get('volume_increase', False),
            'volume_decrease': serializer.validated_data.get('volume_decrease', False),
            'reverse': serializer.validated_data.get('reverse', False),
            'pitch_shift': serializer.validated_data.get('pitch_shift', False),
            'loop': serializer.validated_data.get('loop', False),
            'pan': serializer.validated_data.get('pan', False),
            'low_pass': serializer.validated_data.get('low_pass', False),
            'high_pass': serializer.validated_data.get('high_pass', False),
            'compress': serializer.validated_data.get('compress', False),
            'normalize': serializer.validated_data.get('normalize', False),
            'distortion': serializer.validated_data.get('distortion', False),
            'echo': serializer.validated_data.get('echo', False),
        }

        pitch_shift_amount = serializer.validated_data.get('pitch_shift_amount', 0)
        echo_delay = serializer.validated_data.get('echo_delay', 300)
        pan_value = serializer.validated_data.get('pan_value', 0)

        try:
            # Generate the speech using gTTS with retry logic
            tts = self.generate_speech_with_retry(text, language)
            mp3_data = io.BytesIO()
            tts.write_to_fp(mp3_data)
            mp3_data.seek(0)

            # Load the MP3 data into an AudioSegment object
            audio = AudioSegment.from_file(mp3_data, format="mp3")

            # Adjust the speed if necessary
            if speed != 1.0:
                new_frame_rate = int(audio.frame_rate * speed)
                audio = audio._spawn(audio.raw_data, overrides={'frame_rate': new_frame_rate}).set_frame_rate(audio.frame_rate)

            # Apply the selected audio effects
            audio = self.apply_audio_effects(audio, effects, pitch_shift_amount=pitch_shift_amount, echo_delay=echo_delay, pan_value=pan_value)

            # Save the modified audio back to MP3 in-memory
            modified_mp3_data = io.BytesIO()
            audio.export(modified_mp3_data, format="mp3")
            modified_mp3_data.seek(0)

            # Return the modified MP3 data in the response
            response = HttpResponse(modified_mp3_data.getvalue(), content_type='application/octet-stream')
            response['Content-Disposition'] = 'attachment; filename="output.mp3"'
            return response

        except Exception as e:
            error_message = f"Error during text-to-speech conversion: {e}"
            logger.error(error_message)
            return Response({"error": error_message}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
#####################################################HELPING FUNCTIONS#########################################################################


def detect_file_type(file):
    """Detect the file type based on its MIME type."""
    mime = magic.Magic(mime=True)
    file_mime_type = mime.from_buffer(file.read(1024))  # Read first 1024 bytes to detect
    file.seek(0)  # Reset the file pointer after reading

    if file_mime_type == 'application/pdf':
        return 'pdf'
    elif file_mime_type in [
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document',  # docx
        'application/msword']:  # older Word format
        return 'docx'
    elif file_mime_type in [
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',  # xlsx
        'application/vnd.ms-excel']:  # older Excel format
        return 'xlsx'
    elif file_mime_type in [
        'application/vnd.openxmlformats-officedocument.presentationml.presentation',  # pptx
        'application/vnd.ms-powerpoint']:  # older PowerPoint format
        return 'pptx'
    elif file_mime_type == 'text/plain':
        return 'txt'
    elif file_mime_type == 'text/markdown':
        return 'md'
    elif file_mime_type == 'application/epub+zip':
        return 'epub'
    
    # If the file is detected as a zip file, check for known Office format structures
    elif file_mime_type == 'application/zip':
        file.seek(0)
        with zipfile.ZipFile(file, 'r') as z:
            # Check for the presence of files that indicate it's a pptx/docx/xlsx file
            if any(name.startswith('ppt/') for name in z.namelist()):
                return 'pptx'
            elif any(name.startswith('word/') for name in z.namelist()):
                return 'docx'
            elif any(name.startswith('xl/') for name in z.namelist()):
                return 'xlsx'
    
    raise ValueError("Unsupported file type")

MAX_TEXT_LENGTH = 3000  # Define the character limit

def check_text_length(text):
    """Check if text exceeds the maximum length and raise an error if it does."""
    if len(text) > MAX_TEXT_LENGTH:
        raise ValueError(f"Text exceeds the maximum allowed length of {MAX_TEXT_LENGTH} characters.")
    return text

def extract_text_from_pdf(file):
    """Extract text from a PDF file."""
    pdf_reader = PdfReader(file)
    text = ''
    for page in pdf_reader.pages:
        text += page.extract_text() or ''  # Handle None case
        check_text_length(text)  # Check after each page to stop early if needed
    return text

def extract_text_from_docx(file):
    """Extract text from a DOCX file."""
    doc = Document(file)
    text = '\n'.join([paragraph.text for paragraph in doc.paragraphs])
    check_text_length(text)
    return text

def extract_text_from_xlsx(file):
    """Extract text from an XLSX file."""
    file.seek(0)
    
    with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp_file:
        tmp_file.write(file.read())
        tmp_file.flush()
        tmp_file_name = tmp_file.name

    try:
        wb = load_workbook(tmp_file_name)
        text = ''
        for sheet in wb:
            for row in sheet.iter_rows(values_only=True):
                text += ' '.join([str(cell) for cell in row if cell is not None]) + '\n'
                check_text_length(text)  # Check after each row to stop early if needed
        return text
    except Exception as e:
        raise ValueError(f"Error processing XLSX file: {str(e)}")
    finally:
        os.remove(tmp_file_name)

def extract_text_from_txt(file):
    """Extract text from a TXT file."""
    text = file.read().decode('utf-8')
    check_text_length(text)
    return text

def extract_text_from_md(file):
    """Extract text from a Markdown file."""
    text = markdown2.markdown(file.read().decode('utf-8'))
    check_text_length(text)
    return text

def extract_text_from_epub(file):
    """Extract text from an EPUB file."""
    with tempfile.NamedTemporaryFile(delete=False, suffix='.epub') as tmp_file:
        tmp_file.write(file.read())
        tmp_file.flush()
        tmp_file_name = tmp_file.name

    try:
        book = epub.read_epub(tmp_file_name)
        text = ''
        for item in book.get_items():
            if isinstance(item, epub.EpubHtml):
                text += item.get_body_content().decode('utf-8')
                check_text_length(text)  # Check after each content item

        if not text.strip():
            raise ValueError("No text extracted from the EPUB file.")

        return text

    except Exception as e:
        logger.error(f"Error extracting text from EPUB: {e}")
        return ""

    finally:
        os.remove(tmp_file_name)
######################################################################################################################################################################################################



class FileDataCreateAPIView(APIView):
    """
    API view to create a new FileData entry.
    """
    def post(self, request, *args, **kwargs):
        # Deserialize the incoming data
        serializer = FileDataSerializer(data=request.data)
        
        # Validate and save the data
        if serializer.is_valid():
            file_data = serializer.save()  # Save the file data to the database
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class FileDataListAPIView(APIView):
    """
    API view to retrieve FileData entries filtered by email.
    """
    def get(self, request, *args, **kwargs):
        email = request.query_params.get('email', '').strip()

        if email:
            file_data = FileData.objects.filter(email=email)
        else:
            file_data = FileData.objects.all()

        serializer = FileDataSerializer(file_data, many=True)
        return Response(serializer.data)
