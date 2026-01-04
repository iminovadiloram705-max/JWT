from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from .models import Task

User = get_user_model()


class TaskAPITestCase(TestCase):
    """
    Тесты для API задач
    """
    
    def setUp(self):
        """
        Подготовка тестовых данных
        """
        self.client = APIClient()
        
        # Создаем тестовых пользователей
        self.user1 = User.objects.create_user(
            email='user1@test.com',
            username='user1',
            password='testpass123'
        )
        
        self.user2 = User.objects.create_user(
            email='user2@test.com',
            username='user2',
            password='testpass123'
        )
        
        # Создаем задачи для пользователя 1
        self.task1 = Task.objects.create(
            title='Задача 1',
            description='Описание задачи 1',
            owner=self.user1
        )
        
        self.task2 = Task.objects.create(
            title='Задача 2',
            description='Описание задачи 2',
            is_completed=True,
            owner=self.user1
        )
        
        # Создаем задачу для пользователя 2
        self.task3 = Task.objects.create(
            title='Задача 3',
            description='Описание задачи 3',
            owner=self.user2
        )
    
    def test_get_tasks_list_without_auth(self):
        """
        Тест получения списка задач без авторизации
        """
        response = self.client.get('/api/tasks/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 3)
    
    def test_get_task_detail_without_auth(self):
        """
        Тест получения одной задачи без авторизации
        """
        response = self.client.get(f'/api/tasks/{self.task1.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], 'Задача 1')
    
    def test_create_task_without_auth(self):
        """
        Тест создания задачи без авторизации (должно быть запрещено)
        """
        data = {
            'title': 'Новая задача',
            'description': 'Описание'
        }
        response = self.client.post('/api/tasks/', data)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_create_task_with_auth(self):
        """
        Тест создания задачи с авторизацией
        """
        self.client.force_authenticate(user=self.user1)
        
        data = {
            'title': 'Новая задача',
            'description': 'Описание новой задачи',
            'is_completed': False
        }
        
        response = self.client.post('/api/tasks/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['title'], 'Новая задача')
        self.assertEqual(response.data['owner'], 'user1@test.com')
        
        # Проверяем, что задача создана в БД
        self.assertEqual(Task.objects.count(), 4)
    
    def test_update_own_task(self):
        """
        Тест обновления своей задачи
        """
        self.client.force_authenticate(user=self.user1)
        
        data = {
            'is_completed': True
        }
        
        response = self.client.patch(f'/api/tasks/{self.task1.id}/', data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['is_completed'])
        
        # Проверяем обновление в БД
        self.task1.refresh_from_db()
        self.assertTrue(self.task1.is_completed)
    
    def test_update_other_user_task(self):
        """
        Тест обновления чужой задачи (должно быть запрещено)
        """
        self.client.force_authenticate(user=self.user1)
        
        data = {
            'is_completed': True
        }
        
        response = self.client.patch(f'/api/tasks/{self.task3.id}/', data)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    def test_delete_own_task(self):
        """
        Тест удаления своей задачи
        """
        self.client.force_authenticate(user=self.user1)
        
        response = self.client.delete(f'/api/tasks/{self.task1.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        
        # Проверяем, что задача удалена из БД
        self.assertEqual(Task.objects.filter(id=self.task1.id).count(), 0)
    
    def test_delete_other_user_task(self):
        """
        Тест удаления чужой задачи (должно быть запрещено)
        """
        self.client.force_authenticate(user=self.user1)
        
        response = self.client.delete(f'/api/tasks/{self.task3.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        
        # Проверяем, что задача не удалена
        self.assertEqual(Task.objects.filter(id=self.task3.id).count(), 1)


class UserAuthTestCase(TestCase):
    """
    Тесты для аутентификации
    """
    
    def setUp(self):
        """
        Подготовка тестовых данных
        """
        self.client = APIClient()
        
        self.user_data = {
            'email': 'test@example.com',
            'username': 'testuser',
            'password': 'testpass123',
            'password2': 'testpass123'
        }
    
    def test_user_registration(self):
        """
        Тест регистрации пользователя
        """
        response = self.client.post('/api/auth/register/', self.user_data)
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('user', response.data)
        self.assertEqual(response.data['user']['email'], 'test@example.com')
        
        # Проверяем, что пользователь создан в БД
        self.assertTrue(User.objects.filter(email='test@example.com').exists())
    
    def test_user_registration_password_mismatch(self):
        """
        Тест регистрации с несовпадающими паролями
        """
        data = self.user_data.copy()
        data['password2'] = 'wrongpassword'
        
        response = self.client.post('/api/auth/register/', data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_user_login(self):
        """
        Тест входа пользователя
        """
        # Сначала регистрируем пользователя
        User.objects.create_user(
            email='test@example.com',
            username='testuser',
            password='testpass123'
        )
        
        # Пытаемся войти
        login_data = {
            'email': 'test@example.com',
            'password': 'testpass123'
        }
        
        response = self.client.post('/api/auth/login/', login_data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
    
    def test_user_login_wrong_password(self):
        """
        Тест входа с неправильным паролем
        """
        User.objects.create_user(
            email='test@example.com',
            username='testuser',
            password='testpass123'
        )
        
        login_data = {
            'email': 'test@example.com',
            'password': 'wrongpassword'
        }
        
        response = self.client.post('/api/auth/login/', login_data)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_get_profile(self):
        """
        Тест получения профиля
        """
        user = User.objects.create_user(
            email='test@example.com',
            username='testuser',
            password='testpass123'
        )
        
        self.client.force_authenticate(user=user)
        
        response = self.client.get('/api/auth/profile/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], 'test@example.com')
    
    def test_get_profile_without_auth(self):
        """
        Тест получения профиля без авторизации
        """
        response = self.client.get('/api/auth/profile/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)