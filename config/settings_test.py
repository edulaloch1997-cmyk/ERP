"""
Settings for TEST/Development environment.
Usage:
  python manage.py runserver --settings=config.settings_test
  export DJANGO_SETTINGS_MODULE=config.settings_test

Differences from production:
  - Uses db.sqlite3 (copy of prod, refreshed monthly)  
  - DEBUG = True
  - Separate MEDIA_ROOT to avoid overwriting prod files
  - Can run on different port
"""
from .settings import *

DEBUG = True

# Point to local DB (same folder, same name — sync_test.sh puts it here)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

MEDIA_ROOT = BASE_DIR / 'media_test'
MEDIA_URL = '/media_test/'

# Disable email sending in test
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# Add banner so you never confuse test with prod
TEST_ENVIRONMENT = True
