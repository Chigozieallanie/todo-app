from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework.authtoken.models import Token
from .models import Todo, UserProfile


class AuthTests(TestCase):

    def setUp(self):
        self.client = APIClient()

    def test_register(self):
        response = self.client.post('/api/users/register/', {
            'username': 'testuser',
            'email': 'test@gmail.com',
            'password': 'test1234',
            'password_confirm': 'test1234'
        }, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertIn('message', response.data)

    def test_login_unverified(self):
        # Register user but don't verify
        self.client.post('/api/users/register/', {
            'username': 'unverified',
            'email': 'unverified@gmail.com',
            'password': 'test1234',
            'password_confirm': 'test1234'
        }, format='json')

        # Try to login without verifying
        response = self.client.post('/api/users/login/', {
            'username': 'unverified',
            'password': 'test1234'
        }, format='json')
        self.assertEqual(response.status_code, 401)
        self.assertIn('error', response.data)

    def test_login_verified(self):
        # Register user
        self.client.post('/api/users/register/', {
            'username': 'verified',
            'email': 'verified@gmail.com',
            'password': 'test1234',
            'password_confirm': 'test1234'
        }, format='json')

        # Manually verify the user
        profile = UserProfile.objects.get(user__username='verified')
        profile.is_verified = True
        profile.save()

        # Login
        response = self.client.post('/api/users/login/', {
            'username': 'verified',
            'password': 'test1234'
        }, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertIn('token', response.data)


class TodoTests(TestCase):

    def setUp(self):
        self.client = APIClient()

        # Create and verify a user
        self.user = User.objects.create_user(
            username='todouser',
            email='todouser@gmail.com',
            password='test1234'
        )
        UserProfile.objects.create(user=self.user, is_verified=True)
        self.token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.token.key}')

    def test_create_todo(self):
        response = self.client.post('/api/todos/', {
            'name': 'Test todo',
            'deadline': '2026-12-01T10:00:00Z',
            'percentage': 0
        }, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['name'], 'Test todo')

    def test_get_todos(self):
        Todo.objects.create(
            user=self.user,
            name='My todo',
            deadline='2026-12-01T10:00:00Z',
            percentage=0
        )
        response = self.client.get('/api/todos/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)

    def test_update_todo(self):
        todo = Todo.objects.create(
            user=self.user,
            name='Old name',
            deadline='2026-12-01T10:00:00Z',
            percentage=0
        )
        response = self.client.patch(f'/api/todos/{todo.id}/', {
            'name': 'New name'
        }, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['name'], 'New name')

    def test_delete_todo(self):
        todo = Todo.objects.create(
            user=self.user,
            name='Delete me',
            deadline='2026-12-01T10:00:00Z',
            percentage=0
        )
        response = self.client.delete(f'/api/todos/{todo.id}/')
        self.assertEqual(response.status_code, 204)