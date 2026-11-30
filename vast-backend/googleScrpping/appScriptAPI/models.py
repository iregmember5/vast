from django.db import models
from datetime import datetime

class FileData(models.Model):
    email = models.CharField(max_length=100, default='')
    language = models.CharField(max_length=100)
    speed = models.FloatField()  # Use appropriate type based on the 'speed' data
    effects = models.TextField()  # Store selected effects as text, possibly as a comma-separated list
    file = models.TextField(null=True, blank=True)  # Optional field for base64 encoded file data
    file_name = models.CharField(max_length=255, null=True, blank=True)  # Optional field for file name
    file_type = models.CharField(max_length=50, null=True, blank=True)  # Optional field for file type
    text_input = models.TextField(null=True, blank=True)  # Optional field to store text input if applicable
    docs_value = models.TextField(null=True, blank=True)  # Optional field to store documents value if applicable
    audio_file = models.TextField(null=True, blank=True)  # Field to store base64-encoded audio file
    date = models.DateField(default=datetime.now) 
    time = models.TimeField(null=True, blank=True )  # Automatically updates to now every time the object is saved

    def __str__(self):
        return self.file_name or "Unnamed File"
