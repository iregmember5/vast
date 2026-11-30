from __future__ import absolute_import, unicode_literals
import os
from celery import Celery
from django.conf import settings

# set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'googleScrpping.settings')

# create a Celery instance and configure it using the settings from Django
app = Celery('googleScrpping')

# Load task modules from all registered Django app configs.
app.config_from_object(settings, namespace='CELERY')

# Auto-discover tasks in all installed apps
app.autodiscover_tasks()

@app.task(bind=True)

def debug(self):
    print(f'Request: {self.request!r}')
