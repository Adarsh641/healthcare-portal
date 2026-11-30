from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from accounts.models import UserProfile
from facilities.models import Facility


class AccountsTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_citizen_registration_success(self):
        url = reverse('accounts:register')
        data = {
            'username': 'newcitizen',
            'full_name': 'New Citizen Test',
            'email': 'newcitizen@example.com',
            'mobile_number': '9876543210',
            'district': 'Rampur',
            'password': 'StrongPassword123!',
            'confirm_password': 'StrongPassword123!',
        }
        response = self.client.post(url, data, follow=True)
        self.assertEqual(response.status_code, 200)

        # Verify user & profile exist
        user = User.objects.get(username='newcitizen')
        self.assertEqual(user.email, 'newcitizen@example.com')
        self.assertTrue(hasattr(user, 'profile'))
        self.assertEqual(user.profile.role, UserProfile.ROLE_CITIZEN)
        self.assertEqual(user.profile.full_name, 'New Citizen Test')
        self.assertEqual(user.profile.district, 'Rampur')

    def test_password_mismatch_fails_registration(self):
        url = reverse('accounts:register')
        data = {
            'username': 'mismatchuser',
            'full_name': 'Mismatch Test',
            'email': 'mismatch@example.com',
            'password': 'Password123!',
            'confirm_password': 'DifferentPassword456!',
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='mismatchuser').exists())

    def test_dashboard_redirect_for_citizen(self):
        user = User.objects.create_user(username='citizentest', password='password123')
        user.profile.role = UserProfile.ROLE_CITIZEN
        user.profile.save()

        self.client.login(username='citizentest', password='password123')
        response = self.client.get(reverse('accounts:dashboard_redirect'), follow=False)
        self.assertRedirects(response, reverse('reports:citizen_dashboard'))

    def test_dashboard_redirect_for_facility_staff(self):
        user = User.objects.create_user(username='stafftest', password='password123')
        user.profile.role = UserProfile.ROLE_STAFF
        user.profile.save()

        self.client.login(username='stafftest', password='password123')
        response = self.client.get(reverse('accounts:dashboard_redirect'), follow=False)
        self.assertRedirects(response, reverse('dashboard:staff_dashboard'))

    def test_dashboard_redirect_for_health_admin(self):
        user = User.objects.create_user(username='admintest', password='password123')
        user.profile.role = UserProfile.ROLE_HEALTH_ADMIN
        user.profile.save()

        self.client.login(username='admintest', password='password123')
        response = self.client.get(reverse('accounts:dashboard_redirect'), follow=False)
        self.assertRedirects(response, reverse('dashboard:admin_dashboard'))
