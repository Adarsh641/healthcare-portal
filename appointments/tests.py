from datetime import date, time, timedelta
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from django.utils import timezone
from accounts.models import UserProfile
from facilities.models import Facility, Service
from appointments.models import AppointmentSlot, Appointment
from reports.models import Notification


class AppointmentTests(TestCase):
    def setUp(self):
        self.client = Client()

        # Facilities
        self.facility1 = Facility.objects.create(
            name='Rampur PHC',
            facility_type='PHC',
            address='Village Main Road',
            district='Rampur',
            pincode='244921',
            contact_number='1234567890'
        )
        self.facility2 = Facility.objects.create(
            name='Chandpur CHC',
            facility_type='CHC',
            address='Highway Road',
            district='Bijnor',
            pincode='246725',
            contact_number='9876543210'
        )

        # Service
        self.service = Service.objects.create(
            name='General OPD',
            description='Outpatient clinical consultations'
        )

        # Users
        self.citizen1 = User.objects.create_user(username='citizen_one', password='password123')
        self.citizen1.profile.role = UserProfile.ROLE_CITIZEN
        self.citizen1.profile.save()

        self.citizen2 = User.objects.create_user(username='citizen_two', password='password123')
        self.citizen2.profile.role = UserProfile.ROLE_CITIZEN
        self.citizen2.profile.save()

        self.staff_rampur = User.objects.create_user(username='staff_rampur', password='password123')
        self.staff_rampur.profile.role = UserProfile.ROLE_STAFF
        self.staff_rampur.profile.assigned_facility = self.facility1
        self.staff_rampur.profile.save()

        self.staff_chandpur = User.objects.create_user(username='staff_chandpur', password='password123')
        self.staff_chandpur.profile.role = UserProfile.ROLE_STAFF
        self.staff_chandpur.profile.assigned_facility = self.facility2
        self.staff_chandpur.profile.save()

        self.health_admin = User.objects.create_user(username='admin_health', password='password123')
        self.health_admin.profile.role = UserProfile.ROLE_HEALTH_ADMIN
        self.health_admin.profile.save()

        # Slot for tomorrow
        self.tomorrow = timezone.now().date() + timedelta(days=1)
        self.slot1 = AppointmentSlot.objects.create(
            facility=self.facility1,
            service=self.service,
            appointment_date=self.tomorrow,
            start_time=time(9, 0),
            end_time=time(11, 0),
            maximum_patients=2,  # Small capacity to test full slot
            booked_count=0,
            is_active=True
        )

    def test_appointment_booking_and_sequential_token_generation(self):
        # First citizen books
        self.client.login(username='citizen_one', password='password123')
        url = reverse('appointments:book_appointment', args=[self.facility1.pk])
        data = {
            'service': self.service.pk,
            'slot': self.slot1.pk,
            'citizen_notes': 'Experiencing persistent cough and mild fever.'
        }
        response = self.client.post(url, data, follow=True)
        self.assertEqual(response.status_code, 200)

        apt1 = Appointment.objects.filter(citizen=self.citizen1).first()
        self.assertIsNotNone(apt1)
        self.assertEqual(apt1.token_number, 1)
        self.assertTrue(apt1.reference_number.startswith('APT-'))
        self.assertEqual(apt1.status, Appointment.STATUS_CONFIRMED)

        # Slot booked_count must increment to 1
        self.slot1.refresh_from_db()
        self.assertEqual(self.slot1.booked_count, 1)

        # Second citizen books same slot -> token must be 2
        self.client.login(username='citizen_two', password='password123')
        response2 = self.client.post(url, data, follow=True)
        self.assertEqual(response2.status_code, 200)

        apt2 = Appointment.objects.filter(citizen=self.citizen2).first()
        self.assertIsNotNone(apt2)
        self.assertEqual(apt2.token_number, 2)

        self.slot1.refresh_from_db()
        self.assertEqual(self.slot1.booked_count, 2)
        self.assertTrue(self.slot1.is_full)

    def test_full_slot_prevention(self):
        # Fill the slot up to maximum_patients (2)
        self.slot1.booked_count = 2
        self.slot1.save()

        self.client.login(username='citizen_one', password='password123')
        url = reverse('appointments:book_appointment', args=[self.facility1.pk])
        data = {
            'service': self.service.pk,
            'slot': self.slot1.pk,
            'citizen_notes': 'Trying to book a full slot.'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 200)
        # Should not create appointment
        self.assertFalse(Appointment.objects.filter(citizen=self.citizen1).exists())
        self.assertContains(response, 'fully booked')

    def test_citizen_privacy_cannot_view_other_citizen_appointment(self):
        apt = Appointment.objects.create(
            citizen=self.citizen1,
            facility=self.facility1,
            service=self.service,
            slot=self.slot1,
            token_number=1,
            status=Appointment.STATUS_CONFIRMED
        )

        # Citizen 2 tries to view Citizen 1's appointment
        self.client.login(username='citizen_two', password='password123')
        response = self.client.get(reverse('appointments:appointment_detail', args=[apt.reference_number]))
        self.assertEqual(response.status_code, 302)  # Redirected with permission denied

        # Citizen 1 can view their own appointment
        self.client.login(username='citizen_one', password='password123')
        response_owner = self.client.get(reverse('appointments:appointment_detail', args=[apt.reference_number]))
        self.assertEqual(response_owner.status_code, 200)
        self.assertContains(response_owner, apt.reference_number)
        self.assertContains(response_owner, 'Token #1')

    def test_citizen_can_cancel_future_appointment(self):
        self.slot1.booked_count = 1
        self.slot1.save()

        apt = Appointment.objects.create(
            citizen=self.citizen1,
            facility=self.facility1,
            service=self.service,
            slot=self.slot1,
            token_number=1,
            status=Appointment.STATUS_CONFIRMED
        )

        self.client.login(username='citizen_one', password='password123')
        cancel_url = reverse('appointments:cancel_appointment', args=[apt.reference_number])
        response = self.client.post(cancel_url, follow=True)
        self.assertEqual(response.status_code, 200)

        apt.refresh_from_db()
        self.assertEqual(apt.status, Appointment.STATUS_CANCELLED)

        # Slot capacity is released
        self.slot1.refresh_from_db()
        self.assertEqual(self.slot1.booked_count, 0)

    def test_facility_staff_access_scoping(self):
        apt = Appointment.objects.create(
            citizen=self.citizen1,
            facility=self.facility1,
            service=self.service,
            slot=self.slot1,
            token_number=1,
            status=Appointment.STATUS_CONFIRMED
        )

        # Staff of Rampur (facility1) can view appointment
        self.client.login(username='staff_rampur', password='password123')
        response_rampur = self.client.get(reverse('appointments:appointment_detail', args=[apt.reference_number]))
        self.assertEqual(response_rampur.status_code, 200)
        self.assertContains(response_rampur, 'Staff Action: Update Appointment Status')

        # Staff of Chandpur (facility2) CANNOT view Rampur appointment
        self.client.login(username='staff_chandpur', password='password123')
        response_chandpur = self.client.get(reverse('appointments:appointment_detail', args=[apt.reference_number]))
        self.assertEqual(response_chandpur.status_code, 302)

        # Health Admin can view and update
        self.client.login(username='admin_health', password='password123')
        response_admin = self.client.get(reverse('appointments:appointment_detail', args=[apt.reference_number]))
        self.assertEqual(response_admin.status_code, 200)

    def test_staff_status_update(self):
        apt = Appointment.objects.create(
            citizen=self.citizen1,
            facility=self.facility1,
            service=self.service,
            slot=self.slot1,
            token_number=1,
            status=Appointment.STATUS_CONFIRMED
        )

        self.client.login(username='staff_rampur', password='password123')
        url = reverse('appointments:appointment_detail', args=[apt.reference_number])
        response = self.client.post(url, {'status': Appointment.STATUS_COMPLETED}, follow=True)
        self.assertEqual(response.status_code, 200)

        apt.refresh_from_db()
        self.assertEqual(apt.status, Appointment.STATUS_COMPLETED)

    def test_automatic_notification_on_appointment_status_change(self):
        # Clear existing notifications
        Notification.objects.filter(user=self.citizen1).delete()

        apt = Appointment.objects.create(
            citizen=self.citizen1,
            facility=self.facility1,
            service=self.service,
            slot=self.slot1,
            token_number=1,
            status=Appointment.STATUS_REQUESTED
        )

        # Staff updates status to Confirmed
        self.client.login(username='staff_rampur', password='password123')
        url = reverse('appointments:appointment_detail', args=[apt.reference_number])
        response = self.client.post(url, {'status': Appointment.STATUS_CONFIRMED}, follow=True)
        self.assertEqual(response.status_code, 200)

        notif = Notification.objects.filter(user=self.citizen1, related_appointment=apt).first()
        self.assertIsNotNone(notif)
        self.assertEqual(notif.notification_type, Notification.TYPE_APPOINTMENT)
        self.assertIn('Confirmed', notif.message)
        self.assertFalse(notif.is_read)
