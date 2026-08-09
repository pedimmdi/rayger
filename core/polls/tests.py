from rest_framework.test import APIClient
from rest_framework import status
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta
from accounts.models import User
from .models import Poll, Option, Vote, Category, Comment


class PollModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='author@test.com',
            password='testpass123'
        )
        self.category = Category.objects.create(name='Tech', slug='tech')

    def test_create_poll(self):
        poll = Poll.objects.create(
            question='Is Python great?',
            author=self.user,
            category=self.category,
        )
        Option.objects.create(poll=poll, text='Yes')
        Option.objects.create(poll=poll, text='No')

        self.assertEqual(poll.question, 'Is Python great?')
        self.assertEqual(poll.options.count(), 2)
        self.assertTrue(poll.is_active)
        self.assertFalse(poll.is_expired)
        self.assertTrue(poll.is_open)

    def test_expired_poll(self):
        poll = Poll.objects.create(
            question='Old poll?',
            author=self.user,
            expires_at=timezone.now() - timedelta(hours=1),
        )
        self.assertTrue(poll.is_expired)
        self.assertFalse(poll.is_open)

    def test_soft_delete(self):
        poll = Poll.objects.create(question='Delete me', author=self.user)
        poll.is_active = False
        poll.save()
        self.assertFalse(poll.is_active)
        self.assertFalse(poll.is_open)


class PollViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.author = User.objects.create_user(
            email='author@test.com',
            password='testpass123'
        )
        self.voter = User.objects.create_user(
            email='voter@test.com',
            password='testpass123'
        )
        self.poll = Poll.objects.create(
            question='Best language?',
            author=self.author,
        )
        self.opt1 = Option.objects.create(poll=self.poll, text='Python')
        self.opt2 = Option.objects.create(poll=self.poll, text='JavaScript')

    def test_poll_list_public(self):
        response = self.client.get(reverse('polls:poll_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Best language?')

    def test_poll_detail_public(self):
        response = self.client.get(reverse('polls:poll_detail', args=[self.poll.pk]))
        self.assertEqual(response.status_code, 200)

    def test_poll_results_public(self):
        response = self.client.get(reverse('polls:poll_results', args=[self.poll.pk]))
        self.assertEqual(response.status_code, 200)

    def test_vote_requires_login(self):
        response = self.client.post(
            reverse('polls:poll_detail', args=[self.poll.pk]),
            {'option': self.opt1.pk}
        )
        self.assertEqual(response.status_code, 302)

    def test_successful_vote(self):
        self.client.login(username='voter@test.com', password='testpass123')
        response = self.client.post(
            reverse('polls:poll_detail', args=[self.poll.pk]),
            {'option': self.opt1.pk}
        )
        self.assertEqual(response.status_code, 302)
        self.opt1.refresh_from_db()
        self.assertEqual(self.opt1.votes, 1)
        self.assertTrue(
            Vote.objects.filter(user=self.voter, poll=self.poll).exists()
        )

    def test_author_cannot_vote(self):
        self.client.login(username='author@test.com', password='testpass123')
        response = self.client.post(
            reverse('polls:poll_detail', args=[self.poll.pk]),
            {'option': self.opt1.pk}
        )
        self.opt1.refresh_from_db()
        self.assertEqual(self.opt1.votes, 0)

    def test_soft_delete_hides_from_list(self):
        self.poll.is_active = False
        self.poll.save()
        response = self.client.get(reverse('polls:poll_list'))
        self.assertNotContains(response, 'Best language?')


class PrivatePollTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.author = User.objects.create_user(
            email='author@test.com',
            password='testpass123'
        )
        self.other = User.objects.create_user(
            email='other@test.com',
            password='testpass123'
        )
        self.private_poll = Poll.objects.create(
            question='Secret poll?',
            author=self.author,
            is_private=True,
        )
        Option.objects.create(poll=self.private_poll, text='A')
        Option.objects.create(poll=self.private_poll, text='B')

    def test_private_hidden_from_anonymous(self):
        response = self.client.get(reverse('polls:poll_list'))
        self.assertNotContains(response, 'Secret poll?')

    def test_private_visible_to_author(self):
        self.client.login(username='author@test.com', password='testpass123')
        response = self.client.get(reverse('polls:poll_list'))
        self.assertContains(response, 'Secret poll?')

    def test_private_accessible_by_direct_link(self):
        response = self.client.get(
            reverse('polls:poll_detail', args=[self.private_poll.pk])
        )
        self.assertEqual(response.status_code, 200)


class PollAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email='api@test.com',
            password='testpass123'
        )
        self.poll = Poll.objects.create(
            question='API poll?',
            author=self.user,
        )
        self.opt1 = Option.objects.create(poll=self.poll, text='Yes')
        self.opt2 = Option.objects.create(poll=self.poll, text='No')

    def test_list_public(self):
        response = self.client.get('/api/v1/polls/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_detail_public(self):
        response = self.client.get(f'/api/v1/polls/{self.poll.pk}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['question'], 'API poll?')

    def test_results_public(self):
        response = self.client.get(f'/api/v1/polls/{self.poll.pk}/results/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_create_requires_auth(self):
        response = self.client.post('/api/v1/polls/', {
            'question': 'New poll?',
            'options': ['A', 'B'],
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_authenticated(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post('/api/v1/polls/', {
            'question': 'New authenticated poll?',
            'options': ['Option A', 'Option B'],
            'allow_multiple': False,
            'is_private': False,
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Poll.objects.filter(question='New authenticated poll?').exists())

    def test_vote_authenticated(self):
        voter = User.objects.create_user(email='voter2@test.com', password='testpass123')
        self.client.force_authenticate(user=voter)
        response = self.client.post(
            f'/api/v1/polls/{self.poll.pk}/vote/',
            {'options': [self.opt1.pk]},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.opt1.refresh_from_db()
        self.assertEqual(self.opt1.votes, 1)
