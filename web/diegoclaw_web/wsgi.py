"""WSGI config for diegoclaw_web project."""
import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'diegoclaw_web.settings')
application = get_wsgi_application()
