"""ASGI entry point for Django and the staff notification socket."""
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django_asgi = get_asgi_application()

from channels.routing import ProtocolTypeRouter, URLRouter
from channels.security.websocket import OriginValidator
from django.conf import settings
from emails.routing import websocket_urlpatterns

application = ProtocolTypeRouter({
    'http': django_asgi,
    'websocket': OriginValidator(
        URLRouter(websocket_urlpatterns),
        [host for host in settings.ALLOWED_HOSTS if host != '*'],
    ),
})
