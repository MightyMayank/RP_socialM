import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'linkedin_publisher_backend.settings')

app = Celery('linkedin_publisher_backend')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()
