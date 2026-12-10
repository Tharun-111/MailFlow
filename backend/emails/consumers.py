"""Staff-only WebSocket notifications for the dashboard."""
import json
import time

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed, InvalidToken

PROTOCOL = 'mailflow.notifications'
TOKEN_PREFIX = 'jwt.'
GROUP = 'email_notifications'


@database_sync_to_async
def staff_token_expiry(raw_token):
    jwt = JWTAuthentication()
    try:
        token = jwt.get_validated_token(raw_token)
        user = jwt.get_user(token)
    except (AuthenticationFailed, InvalidToken):
        return None
    return token['exp'] if user.is_active and user.is_staff else None


class EmailNotificationConsumer(AsyncWebsocketConsumer):
    joined = False

    async def connect(self):
        parts = self.scope.get('subprotocols', [])
        tokens = [p[len(TOKEN_PREFIX):] for p in parts if p.startswith(TOKEN_PREFIX)]
        if PROTOCOL not in parts or len(tokens) != 1 or not tokens[0] or len(tokens[0]) > 4096:
            await self.close(code=4401)
            return
        expiry = await staff_token_expiry(tokens[0])
        if expiry is None:
            await self.close(code=4403)
            return
        self.token_expiry = expiry
        await self.channel_layer.group_add(GROUP, self.channel_name)
        self.joined = True
        # Echo just the app protocol, never the credential.
        await self.accept(subprotocol=PROTOCOL)

    async def disconnect(self, close_code):
        if self.joined:
            await self.channel_layer.group_discard(GROUP, self.channel_name)

    async def email_notification(self, event):
        if time.time() >= self.token_expiry:
            await self.close(code=4401)
            return
        await self.send(text_data=json.dumps(event['data']))
