from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from accounts.models import UserProfile
from facilities.models import Facility, Service, FacilityService, AccessibilityFeature, AvailabilityUpdate


class FacilitiesTests(TestCase):
    def setUp(self):
        self.client = Client()

        self.facility1 = Facility.objects.create(
            name='Rampur PHC',
            facility_type='PHC',
            address='Station Road',
            village='Rampur Village',
            block='Bilaspur',
            district='Rampur',
            pincode='244921',
            contact_number='0595-123456'
        )
        AccessibilityFeature.objects.create(
            facility=self.facility1,
            ramp_available=True,
            wheelchair_accessible=True
        )

        self.facility2 = Facility.objects.create(
            name='Chandpur CHC',
            facility_type='CHC',
            address='Highway Road',
            village='Chandpur',
            block='Chandpur Block',
            district='Bijnor',
            pincode='246725',
            contact_number='01345-654321'
        )

        # Users
        self.citizen = User.objects.create_user(username='citizen_user', password='password123')
        self.citizen.profile.role = UserProfile.ROLE_CITIZEN
        self.citizen.profile.save()

        self.staff_assigned = User.objects.create_user(username='staff_rampur', password='password123')
        self.staff_assigned.profile.role = UserProfile.ROLE_STAFF
        self.staff_assigned.profile.assigned_facility = self.facility1
        self.staff_assigned.profile.save()

        self.staff_unassigned = User.objects.create_user(username='staff_other', password='password123')
        self.staff_unassigned.profile.role = UserProfile.ROLE_STAFF
        self.staff_unassigned.profile.assigned_facility = self.facility2
        self.staff_unassigned.profile.save()

    def test_public_access_facility_directory(self):
        # Unauthenticated user can view directory
        response = self.client.get(reverse('facilities:facility_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Rampur PHC')
        self.assertContains(response, 'Chandpur CHC')

    def test_facility_search_by_query(self):
        response = self.client.get(reverse('facilities:facility_list'), {'q': 'Bilaspur'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Rampur PHC')
        self.assertNotContains(response, 'Chandpur CHC')

    def test_facility_filter_by_type(self):
        response = self.client.get(reverse('facilities:facility_list'), {'type': 'CHC'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Chandpur CHC')
        self.assertNotContains(response, 'Rampur PHC')

    def test_facility_detail_view(self):
        response = self.client.get(reverse('facilities:facility_detail', args=[self.facility1.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Rampur PHC')
        self.assertContains(response, 'Ramp with Handrails')

    def test_facility_edit_permission_denied_for_citizen(self):
        self.client.login(username='citizen_user', password='password123')
        response = self.client.get(reverse('facilities:facility_edit', args=[self.facility1.pk]))
        # Citizen cannot edit facility -> redirected with error
        self.assertEqual(response.status_code, 302)

    def test_facility_edit_denied_for_other_facility_staff(self):
        # staff_unassigned is assigned to facility2, trying to edit facility1
        self.client.login(username='staff_other', password='password123')
        response = self.client.get(reverse('facilities:facility_edit', args=[self.facility1.pk]))
        self.assertEqual(response.status_code, 302)

    def test_facility_edit_allowed_for_assigned_staff(self):
        self.client.login(username='staff_rampur', password='password123')
        response = self.client.get(reverse('facilities:facility_edit', args=[self.facility1.pk]))
        self.assertEqual(response.status_code, 200)
