"""Credential-free settings for a loopback-only MailFlow demo, not deployment."""

from .settings import *  # noqa: F403 — Django settings overlay

DEBUG = True
SECRET_KEY = 'insecure-mailflow-demo-key-not-for-deployment'
ALLOWED_HOSTS = ['localhost', '127.0.0.1']
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.demo.sqlite3',
    }
}
MEDIA_ROOT = BASE_DIR / 'demo_media'
PDF_OUTPUT_DIR = MEDIA_ROOT / 'pdfs'
PDF_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
CHANNEL_LAYERS = {
    'default': {'BACKEND': 'channels.layers.InMemoryChannelLayer'},
}
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_BROKER_URL = 'memory://'
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
DEFAULT_FROM_EMAIL = 'MailFlow Demo <demo@example.invalid>'
ANTHROPIC_API_KEY = ''
