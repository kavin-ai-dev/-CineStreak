from .settings import *
import secrets
SECRET_KEY = secrets.token_urlsafe(64)
DATABASES = {'default': {'ENGINE':'django.db.backends.sqlite3', 'NAME': ':memory:'}}
ALLOWED_HOSTS = ['testserver','localhost','127.0.0.1']
