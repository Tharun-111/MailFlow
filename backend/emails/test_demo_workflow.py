"""Smoke tests for MailFlow's authenticated local demo workflow."""

from io import StringIO

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.management import call_command
from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APITestCase

from .models import EmailLog, EmailTemplate


@override_settings(
    ANTHROPIC_API_KEY='',
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    CELERY_TASK_ALWAYS_EAGER=True,
    CELERY_TASK_EAGER_PROPAGATES=True,
    CELERY_BROKER_URL='memory://',
)
class DemoWorkflowTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        get_user_model().objects.create_user('demo', password='local-test-password')
        call_command('seed_templates', stdout=StringIO())

    def sign_in(self):
        response = self.client.post(reverse('token_obtain_pair'), {
            'username': 'demo', 'password': 'local-test-password',
        })
        self.assertEqual(response.status_code, 200, response.data)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")

    def test_login_student_crud_and_template_preview(self):
        students_url = '/api/students/'
        self.assertEqual(self.client.get(students_url).status_code, 401)
        self.sign_in()
        created = self.client.post(students_url, {
            'name': 'Asha Demo', 'email': 'asha@example.invalid',
        })
        self.assertEqual(created.status_code, 201, created.data)
        student_url = f"{students_url}{created.data['id']}/"
        self.assertEqual(self.client.get(student_url).data['name'], 'Asha Demo')
        self.assertEqual(self.client.patch(student_url, {'course': 'Python'}).status_code, 200)

        template = EmailTemplate.objects.get(type='weekly_schedule')
        preview = self.client.post(reverse('email-template-preview', args=[template.pk]), {
            'context': {'name': 'Asha Demo'},
        }, format='json')
        self.assertEqual(preview.status_code, 200, preview.data)
        self.assertIn('Asha Demo', preview.data['body'])
        self.assertNotIn('{{name}}', preview.data['body'])
        self.assertFalse(EmailLog.objects.exists())

        self.assertEqual(self.client.delete(student_url).status_code, 204)
        self.assertEqual(self.client.get(student_url).status_code, 404)

    def test_single_message_stays_in_memory_and_creates_log(self):
        self.sign_in()
        student = self.client.post('/api/students/', {
            'name': 'Asha Demo', 'email': 'asha@example.invalid',
        })
        self.assertEqual(student.status_code, 201, student.data)
        queued = self.client.post('/api/emails/trigger/send_single/', {
            'student_id': student.data['id'], 'email_type': 'weekly_schedule',
        })
        self.assertEqual(queued.status_code, 200, queued.data)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['asha@example.invalid'])
        log = EmailLog.objects.get()
        self.assertEqual(log.status, EmailLog.Status.SENT)
        response = self.client.get('/api/logs/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 1)
