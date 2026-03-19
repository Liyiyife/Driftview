from django.test import Client, TestCase
from django.urls import reverse

from .models import UserModel


class UserFlowTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = UserModel.objects.create_user(username='demo', password='pass1234', phone='5551234')

    def test_login_page_loads(self):
        response = self.client.get(reverse('users:login'))
        self.assertEqual(response.status_code, 200)

    def test_notifications_requires_login(self):
        response = self.client.get(reverse('users:notification_list'))
        self.assertEqual(response.status_code, 302)
