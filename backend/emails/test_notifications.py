"""Regression tests for the ASGI dashboard notification boundary."""
from datetime import timedelta

from channels.layers import get_channel_layer
from channels.testing import WebsocketCommunicator
from django.contrib.auth import get_user_model
from django.test import TransactionTestCase
from django.utils import timezone
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from core.asgi import application
from .consumers import GROUP, PROTOCOL


class NotificationTests(TransactionTestCase):
    def setUp(self):
        users = get_user_model()
        self.staff = users.objects.create_user('staff', is_staff=True)
        self.viewer = users.objects.create_user('viewer')
        self.disabled = users.objects.create_user('disabled', is_staff=True, is_active=False)

    def socket(self, token=None, origin=b'http://localhost:3000'):
        protocols = [PROTOCOL] if token is None else [PROTOCOL, f'jwt.{token}']
        return WebsocketCommunicator(
            application, '/ws/notifications/',
            headers=[(b'origin', origin)], subprotocols=protocols,
        )

    async def rejects(self, *args, **kwargs):
        ws = self.socket(*args, **kwargs)
        try:
            connected, _ = await ws.connect()
            self.assertFalse(connected)
        finally:
            await ws.disconnect()

    async def test_missing_token_denied(self):
        await self.rejects()

    async def test_invalid_inactive_nonstaff_and_refresh_tokens_denied(self):
        expired = AccessToken.for_user(self.staff)
        expired.set_exp(from_time=timezone.now(), lifetime=timedelta(minutes=-1))
        for token in [
            'not-a-token',
            str(AccessToken.for_user(self.viewer)),
            str(AccessToken.for_user(self.disabled)),
            str(RefreshToken.for_user(self.staff)),
            str(expired),
        ]:
            await self.rejects(token)

    async def test_foreign_origin_denied_with_valid_staff_token(self):
        await self.rejects(str(AccessToken.for_user(self.staff)), origin=b'https://example.invalid')

    async def test_staff_receives_group_event_without_echoing_token(self):
        ws = self.socket(str(AccessToken.for_user(self.staff)))
        try:
            connected, protocol = await ws.connect()
            self.assertTrue(connected)
            self.assertEqual(protocol, PROTOCOL)
            payload = {'student_name': 'Sample Student', 'success': True}
            await get_channel_layer().group_send(GROUP, {'type': 'email_notification', 'data': payload})
            self.assertEqual(await ws.receive_json_from(), payload)
        finally:
            await ws.disconnect()
