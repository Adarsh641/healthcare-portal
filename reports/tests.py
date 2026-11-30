from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from accounts.models import UserProfile
from facilities.models import Facility
from reports.models import ReportCategory, ServiceReport, ReportUpdate, Notification


class ReportsTests(TestCase):
    def setUp(self):
        self.client = Client()

        self.facility = Facility.objects.create(
            name='Rampur PHC',
            facility_type='PHC',
            address='Village Road',
            district='Rampur',
            pincode='244921',
            contact_number='1234567890'
        )

        self.category = ReportCategory.objects.create(
            name='Medicine Shortage',
            description='Essential medicine out of stock'
        )

        # Citizen 1
        self.citizen1 = User.objects.create_user(username='citizen1', password='password123')
        self.citizen1.profile.role = UserProfile.ROLE_CITIZEN
        self.citizen1.profile.save()

        # Citizen 2
        self.citizen2 = User.objects.create_user(username='citizen2', password='password123')
        self.citizen2.profile.role = UserProfile.ROLE_CITIZEN
        self.citizen2.profile.save()

        # Staff for facility
        self.staff_user = User.objects.create_user(username='staff1', password='password123')
        self.staff_user.profile.role = UserProfile.ROLE_STAFF
        self.staff_user.profile.assigned_facility = self.facility
        self.staff_user.profile.save()

        # Admin
        self.admin_user = User.objects.create_user(username='admin_health', password='password123')
        self.admin_user.profile.role = UserProfile.ROLE_HEALTH_ADMIN
        self.admin_user.profile.save()

    def test_citizen_report_submission_creates_reference_and_new_status(self):
        self.client.login(username='citizen1', password='password123')
        url = reverse('reports:report_submit')
        data = {
            'facility': self.facility.pk,
            'category': self.category.pk,
            'incident_date': timezone.now().date(),
            'description': 'The pharmacy had no antibiotics or paracetamol for fever.',
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302)

        report = ServiceReport.objects.filter(citizen=self.citizen1).first()
        self.assertIsNotNone(report)
        self.assertTrue(report.reference_number.startswith('PHA-'))
        self.assertEqual(report.status, ServiceReport.STATUS_NEW)

        # Check notification was created for citizen
        self.assertTrue(Notification.objects.filter(user=self.citizen1).exists())

    def test_citizen_cannot_view_other_citizens_report(self):
        report = ServiceReport.objects.create(
            citizen=self.citizen1,
            facility=self.facility,
            category=self.category,
            description='Report by Citizen 1',
            status=ServiceReport.STATUS_NEW
        )

        # Citizen 2 logs in and tries to access Citizen 1's report
        self.client.login(username='citizen2', password='password123')
        response = self.client.get(reverse('reports:report_detail', args=[report.reference_number]))
        self.assertEqual(response.status_code, 302)  # Permission denied redirected

    def test_citizen_can_view_own_report(self):
        report = ServiceReport.objects.create(
            citizen=self.citizen1,
            facility=self.facility,
            category=self.category,
            description='Report by Citizen 1',
            status=ServiceReport.STATUS_NEW
        )

        self.client.login(username='citizen1', password='password123')
        response = self.client.get(reverse('reports:report_detail', args=[report.reference_number]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, report.reference_number)

    def test_internal_note_visibility(self):
        report = ServiceReport.objects.create(
            citizen=self.citizen1,
            facility=self.facility,
            category=self.category,
            description='Report by Citizen 1',
            status=ServiceReport.STATUS_IN_PROGRESS
        )

        ReportUpdate.objects.create(
            report=report,
            updated_by=self.staff_user,
            message='Public remark visible to citizen.',
            is_visible_to_citizen=True,
            old_status=ServiceReport.STATUS_NEW,
            new_status=ServiceReport.STATUS_IN_PROGRESS
        )

        ReportUpdate.objects.create(
            report=report,
            updated_by=self.staff_user,
            message='Confidential internal note for district inquiry team only.',
            is_visible_to_citizen=False,
            old_status=ServiceReport.STATUS_IN_PROGRESS,
            new_status=ServiceReport.STATUS_IN_PROGRESS
        )

        # Citizen view
        self.client.login(username='citizen1', password='password123')
        res_citizen = self.client.get(reverse('reports:report_detail', args=[report.reference_number]))
        self.assertContains(res_citizen, 'Public remark visible to citizen.')
        self.assertNotContains(res_citizen, 'Confidential internal note for district inquiry team only.')

        # Staff view
        self.client.login(username='staff1', password='password123')
        res_staff = self.client.get(reverse('reports:report_detail', args=[report.reference_number]))
        self.assertContains(res_staff, 'Public remark visible to citizen.')
        self.assertContains(res_staff, 'Confidential internal note for district inquiry team only.')

    def test_file_upload_validation_rejects_non_image(self):
        self.client.login(username='citizen1', password='password123')
        url = reverse('reports:report_submit')
        invalid_file = SimpleUploadedFile("malicious.txt", b"plain text content", content_type="text/plain")

        data = {
            'facility': self.facility.pk,
            'category': self.category.pk,
            'incident_date': timezone.now().date(),
            'description': 'Attempting upload of text file instead of image.',
            'photo': invalid_file
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Unsupported file extension')
        self.assertFalse(ServiceReport.objects.filter(description__contains='Attempting upload').exists())

    def test_automatic_notification_on_report_status_change(self):
        report = ServiceReport.objects.create(
            citizen=self.citizen1,
            facility=self.facility,
            category=self.category,
            description='Report for notification test',
            status=ServiceReport.STATUS_NEW
        )

        # Clear existing notifications
        Notification.objects.filter(user=self.citizen1).delete()

        # Staff updates status to In Progress
        self.client.login(username='staff1', password='password123')
        url = reverse('reports:report_detail', args=[report.reference_number])
        response = self.client.post(url, {
            'new_status': ServiceReport.STATUS_IN_PROGRESS,
            'message': 'Investigation underway by technical team.',
            'is_visible_to_citizen': True,
        }, follow=True)
        self.assertEqual(response.status_code, 200)

        # Check notification created for citizen
        notif = Notification.objects.filter(user=self.citizen1, related_report=report).first()
        self.assertIsNotNone(notif)
        self.assertEqual(notif.notification_type, Notification.TYPE_REPORT)
        self.assertIn('In Progress', notif.message)
        self.assertFalse(notif.is_read)

    def test_users_cannot_access_other_users_notifications(self):
        notif1 = Notification.objects.create(
            user=self.citizen1,
            title='Confidential Alert for Citizen 1',
            message='Private update',
            notification_type=Notification.TYPE_GENERAL
        )

        # Citizen 2 logs in and visits notifications
        self.client.login(username='citizen2', password='password123')
        response = self.client.get(reverse('reports:notifications'))
        self.assertNotContains(response, 'Confidential Alert for Citizen 1')

        # Citizen 2 tries to mark Citizen 1's notification as read
        mark_url = reverse('reports:mark_notification_read', args=[notif1.pk])
        response = self.client.get(mark_url)
        self.assertEqual(response.status_code, 404)
        notif1.refresh_from_db()
        self.assertFalse(notif1.is_read)

    def test_mark_individual_and_all_notifications_as_read(self):
        n1 = Notification.objects.create(user=self.citizen1, title='Notice 1', message='Msg 1')
        n2 = Notification.objects.create(user=self.citizen1, title='Notice 2', message='Msg 2')

        self.client.login(username='citizen1', password='password123')

        # Mark single as read
        mark_url = reverse('reports:mark_notification_read', args=[n1.pk])
        res1 = self.client.get(mark_url, follow=True)
        self.assertEqual(res1.status_code, 200)
        n1.refresh_from_db()
        self.assertTrue(n1.is_read)
        n2.refresh_from_db()
        self.assertFalse(n2.is_read)

        # Mark all as read
        res_all = self.client.get(reverse('reports:mark_all_notifications_read'), follow=True)
        self.assertEqual(res_all.status_code, 200)
        n2.refresh_from_db()
        self.assertTrue(n2.is_read)
