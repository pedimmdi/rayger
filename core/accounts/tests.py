from django.test import TestCase, Client
from django.urls import reverse
from .models import User


class AccountsTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            email='user@test.com',
            password='testpass123'
        )

    def test_register(self):
        response = self.client.post(reverse('accounts:register'), {
            'email': 'new@test.com',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(email='new@test.com').exists())

    def test_login(self):
        response = self.client.post(reverse('accounts:login'), {
            'username': 'user@test.com',
            'password': 'testpass123',
        })
        self.assertEqual(response.status_code, 302)

    def test_profile_requires_login(self):
        response = self.client.get(reverse('accounts:profile'))
        self.assertEqual(response.status_code, 302)

    def test_profile_authenticated(self):
        self.client.login(username='user@test.com', password='testpass123')
        response = self.client.get(reverse('accounts:profile'))
        self.assertEqual(response.status_code, 200)

    def test_username_auto_generated(self):
        user = User.objects.create_user(
            email='another@example.com',
            password='testpass123'
        )
        self.assertTrue(user.username)
        self.assertIn('another', user.username)
