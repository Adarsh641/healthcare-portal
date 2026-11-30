from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from accounts.models import UserProfile
from facilities.models import Facility, Service, FacilityService, AccessibilityFeature, AvailabilityUpdate
from reports.models import ReportCategory, ServiceReport, ReportUpdate, Notification
from appointments.models import AppointmentSlot, Appointment


class Command(BaseCommand):
    help = 'Loads realistic sample data for the Public Healthcare Access & Quality Portal'

    def handle(self, *args, **options):
        self.stdout.write("Loading healthcare sample data...")

        # 1. Create Users for all roles
        # System Admin
        sys_admin, created = User.objects.get_or_create(
            username='admin',
            defaults={'email': 'admin@healthcare.gov.in', 'is_staff': True, 'is_superuser': True}
        )
        sys_admin.set_password('admin123')
        sys_admin.save()
        profile, _ = UserProfile.objects.get_or_create(user=sys_admin)
        profile.full_name = 'Dr. Rajesh Sharma (Director)'
        profile.role = UserProfile.ROLE_SYS_ADMIN
        profile.district = 'New Delhi'
        profile.save()

        # Health Administrator
        health_admin, created = User.objects.get_or_create(
            username='health_admin',
            defaults={'email': 'cmo.rampur@healthcare.gov.in', 'is_staff': True}
        )
        health_admin.set_password('admin123')
        health_admin.save()
        profile, _ = UserProfile.objects.get_or_create(user=health_admin)
        profile.full_name = 'Dr. Sunita Verma (CMO)'
        profile.role = UserProfile.ROLE_HEALTH_ADMIN
        profile.district = 'Rampur'
        profile.save()

        # Facility Staff User
        staff_user, created = User.objects.get_or_create(
            username='staff_rampur',
            defaults={'email': 'phc.rampur@healthcare.gov.in', 'is_staff': True}
        )
        staff_user.set_password('staff123')
        staff_user.save()
        staff_profile, _ = UserProfile.objects.get_or_create(user=staff_user)
        staff_profile.full_name = 'Dr. Amit Patel (Medical Officer)'
        staff_profile.role = UserProfile.ROLE_STAFF
        staff_profile.district = 'Rampur'
        staff_profile.save()

        # Second Staff User
        staff_user2, _ = User.objects.get_or_create(
            username='staff_chandpur',
            defaults={'email': 'chc.chandpur@healthcare.gov.in', 'is_staff': True}
        )
        staff_user2.set_password('staff123')
        staff_user2.save()
        staff2_profile, _ = UserProfile.objects.get_or_create(user=staff_user2)
        staff2_profile.full_name = 'Sister Mary Kurian (Senior Nurse)'
        staff2_profile.role = UserProfile.ROLE_STAFF
        staff2_profile.district = 'Bijnor'
        staff2_profile.save()

        # Citizens
        citizen1, _ = User.objects.get_or_create(
            username='citizen_rajesh',
            defaults={'email': 'rajesh.kumar@example.com'}
        )
        citizen1.set_password('citizen123')
        citizen1.save()
        c1_prof, _ = UserProfile.objects.get_or_create(user=citizen1)
        c1_prof.full_name = 'Rajesh Kumar'
        c1_prof.mobile_number = '9876543210'
        c1_prof.district = 'Rampur'
        c1_prof.role = UserProfile.ROLE_CITIZEN
        c1_prof.save()

        citizen2, _ = User.objects.get_or_create(
            username='citizen_anita',
            defaults={'email': 'anita.devi@example.com'}
        )
        citizen2.set_password('citizen123')
        citizen2.save()
        c2_prof, _ = UserProfile.objects.get_or_create(user=citizen2)
        c2_prof.full_name = 'Anita Devi'
        c2_prof.mobile_number = '9812345678'
        c2_prof.district = 'Shivpuri'
        c2_prof.role = UserProfile.ROLE_CITIZEN
        c2_prof.save()

        # 2. Services
        services_data = [
            ("Outpatient Department (OPD)", "General consultation with general physician or medical officer."),
            ("Maternal & Antenatal Care", "Checkups for pregnant women, iron/folic acid distribution, fetal heartbeat monitoring."),
            ("Routine Child Immunization", "Free national schedule vaccines (Polio, BCG, Pentavalent, Rotavirus, Measles-Rubella)."),
            ("Essential Drug Pharmacy", "Free distribution of generic medicines listed on the National Essential Medicines List."),
            ("Diagnostic Pathology Lab", "Basic urine routine, blood hemoglobin, malaria rapid tests, and blood sugar tests."),
            ("24x7 Emergency Care", "Emergency stabilization, trauma dressing, and oxygen support prior to tertiary transfer."),
            ("Labor & Delivery Room", "Safe institutional delivery supervised by trained staff nurse or obstetrician."),
            ("Tuberculosis (DOTS) Centre", "Free sputum testing and DOTS anti-tubercular medication regimens."),
        ]

        service_objs = {}
        for s_name, s_desc in services_data:
            s_obj, _ = Service.objects.get_or_create(name=s_name, defaults={'description': s_desc})
            service_objs[s_name] = s_obj

        # 3. Report Categories
        categories_data = [
            ("Medicine Shortage", "Shortage or non-availability of generic essential drugs, antibiotics, or syrups."),
            ("Staff / Doctor Unavailable", "Absence of duty doctor, nurse, or pharmacist during published operating hours."),
            ("Long Waiting Time", "Severe delays in registration, doctor consultation, or pharmacy dispensation."),
            ("Cleanliness & Sanitation", "Unhygienic toilets, dirty bedsheets, waste accumulation, or pest infestation."),
            ("Infrastructure Deficiency", "Lack of drinking water, broken fan/lights, defective stretcher, or lack of power backup."),
            ("Accessibility Barrier", "Missing wheelchair, broken access ramp, locked accessible toilet, or obstruction."),
            ("Diagnostic Service Unavailable", "Lab technician absent or reagents missing for basic blood or urine tests."),
        ]

        cat_objs = {}
        for c_name, c_desc in categories_data:
            c_obj, _ = ReportCategory.objects.get_or_create(name=c_name, defaults={'description': c_desc})
            cat_objs[c_name] = c_obj

        # 4. Facilities
        facilities_data = [
            {
                'name': 'Rampur Primary Health Centre (PHC)',
                'facility_type': 'PHC',
                'address': 'Main Road, Near Panchayat Bhawan, Bilaspur Tehsil',
                'village': 'Bilaspur Rural',
                'block': 'Bilaspur',
                'district': 'Rampur',
                'state': 'Uttar Pradesh',
                'pincode': '244921',
                'contact_number': '+91-595-2350123',
                'operating_hours': '8:00 AM - 2:00 PM (OPD), 24x7 Emergency Delivery',
                'description': 'Primary healthcare centre catering to 24 surrounding villages with maternal and immunization focus.',
                'latitude': 28.8154,
                'longitude': 79.0256,
                'accessibility': {
                    'ramp_available': True,
                    'wheelchair_accessible': True,
                    'accessible_toilet': True,
                    'parking_available': True,
                    'waiting_area': True,
                    'notes': 'Ramp at main entrance with dual-sided steel handrails. Wheelchair stationed at reception.'
                },
                'availability': {
                    'medicine_status': 'Available',
                    'bed_status': 'Available',
                    'staff_status': 'Available',
                    'average_wait_time': '20-30 minutes',
                    'updated_by': staff_user
                },
                'services': [
                    ('Outpatient Department (OPD)', 'Available', 'Doctor available Monday through Saturday.'),
                    ('Maternal & Antenatal Care', 'Available', 'Every Wednesday special ANC day.'),
                    ('Routine Child Immunization', 'Available', 'Free national vaccines every Thursday.'),
                    ('Essential Drug Pharmacy', 'Limited', 'Paracetamol and amoxicillin available; iron syrup in short supply.'),
                    ('Diagnostic Pathology Lab', 'Available', 'Rapid malaria, hemoglobin, pregnancy test strips in stock.'),
                ]
            },
            {
                'name': 'Chandpur Community Health Centre (CHC)',
                'facility_type': 'CHC',
                'address': 'State Highway 9, Near Bus Terminal, Chandpur',
                'village': 'Chandpur Town',
                'block': 'Chandpur',
                'district': 'Bijnor',
                'state': 'Uttar Pradesh',
                'pincode': '246725',
                'contact_number': '+91-1345-224411',
                'operating_hours': '24x7 Emergency / 9:00 AM - 4:00 PM General OPD',
                'description': '30-bed community health centre with operating theatre, labor ward, and blood storage facility.',
                'latitude': 29.1352,
                'longitude': 78.2718,
                'accessibility': {
                    'ramp_available': True,
                    'wheelchair_accessible': True,
                    'accessible_toilet': False,
                    'parking_available': True,
                    'waiting_area': True,
                    'notes': 'Main ramp renovated in 2025. Accessible washroom renovation currently ongoing.'
                },
                'availability': {
                    'medicine_status': 'Limited',
                    'bed_status': 'Available',
                    'staff_status': 'Available',
                    'average_wait_time': '35-45 minutes',
                    'updated_by': staff_user2
                },
                'services': [
                    ('Outpatient Department (OPD)', 'Available', 'General Physician and Pediatrician on duty.'),
                    ('24x7 Emergency Care', 'Available', 'Night casualty officer with 2 observation beds.'),
                    ('Labor & Delivery Room', 'Available', '24-hour institutional deliveries supported.'),
                    ('Diagnostic Pathology Lab', 'Available', 'Full routine diagnostics operational.'),
                    ('Tuberculosis (DOTS) Centre', 'Available', 'Designated microscopy centre.'),
                ]
            },
            {
                'name': 'Kalyanpur Health & Wellness Sub-Centre',
                'facility_type': 'Sub-Centre',
                'address': 'Post Office Gali, Kalyanpur Village',
                'village': 'Kalyanpur',
                'block': 'Nawabganj',
                'district': 'Barabanki',
                'state': 'Uttar Pradesh',
                'pincode': '225001',
                'contact_number': '+91-9450123890',
                'operating_hours': '9:00 AM - 1:00 PM (Monday to Saturday)',
                'description': 'Village-level Ayushman Arogya Mandir (Sub-Centre) managed by an auxiliary nurse midwife (ANM) and Community Health Officer (CHO).',
                'latitude': 26.9248,
                'longitude': 81.1892,
                'accessibility': {
                    'ramp_available': False,
                    'wheelchair_accessible': False,
                    'accessible_toilet': False,
                    'parking_available': False,
                    'waiting_area': True,
                    'notes': 'Single-story village building with two front steps. Ramp planned under Gram Panchayat fund.'
                },
                'availability': {
                    'medicine_status': 'Limited',
                    'bed_status': 'Unavailable',
                    'staff_status': 'Available',
                    'average_wait_time': '10-15 minutes',
                    'updated_by': health_admin
                },
                'services': [
                    ('Maternal & Antenatal Care', 'Available', 'Conducted by ANM twice a week.'),
                    ('Routine Child Immunization', 'Available', 'Every Tuesday vaccination drive.'),
                    ('Essential Drug Pharmacy', 'Limited', 'Basic ORS, IFA tablets, paracetamol in stock.'),
                ]
            },
            {
                'name': 'Shivpuri District Hospital',
                'facility_type': 'District Hospital',
                'address': 'Hospital Road, Near Court Complex, Shivpuri',
                'village': '',
                'block': 'Shivpuri Urban',
                'district': 'Shivpuri',
                'state': 'Madhya Pradesh',
                'pincode': '473551',
                'contact_number': '+91-7492-223344',
                'operating_hours': '24x7 Emergency, Inpatient, and Trauma Services',
                'description': 'Comprehensive 300-bed tertiary district hospital serving rural populations across Shivpuri and Sheopur districts.',
                'latitude': 25.4321,
                'longitude': 77.6543,
                'accessibility': {
                    'ramp_available': True,
                    'wheelchair_accessible': True,
                    'accessible_toilet': True,
                    'parking_available': True,
                    'waiting_area': True,
                    'notes': 'Elevators equipped with braille buttons. Dedicated disability registration counter at Gate 1.'
                },
                'availability': {
                    'medicine_status': 'Available',
                    'bed_status': 'Limited',
                    'staff_status': 'Available',
                    'average_wait_time': '40-60 minutes',
                    'updated_by': sys_admin
                },
                'services': [
                    ('Outpatient Department (OPD)', 'Available', 'Specialists available across Medicine, Surgery, Ortho, Gynaecology.'),
                    ('24x7 Emergency Care', 'Available', '10-bed trauma stabilization ward.'),
                    ('Essential Drug Pharmacy', 'Available', '3 generic distribution windows operational.'),
                    ('Diagnostic Pathology Lab', 'Available', 'Automated biochemistry and hematology analyzers.'),
                    ('Tuberculosis (DOTS) Centre', 'Available', 'GeneXpert cartridge-based NAAT testing available.'),
                ]
            },
            {
                'name': 'Palampur Civil Government Hospital',
                'facility_type': 'Government Hospital',
                'address': 'Holta Road, Palampur Sub-Division',
                'village': '',
                'block': 'Palampur',
                'district': 'Kangra',
                'state': 'Himachal Pradesh',
                'pincode': '176061',
                'contact_number': '+91-1894-230234',
                'operating_hours': '24x7 Emergency / 9:30 AM - 4:00 PM OPD',
                'description': 'Sub-divisional 100-bed government hospital providing high-altitude clinical services to tea garden and mountain communities.',
                'latitude': 32.1109,
                'longitude': 76.5363,
                'accessibility': {
                    'ramp_available': True,
                    'wheelchair_accessible': True,
                    'accessible_toilet': True,
                    'parking_available': True,
                    'waiting_area': True,
                    'notes': 'Wide ramps linking OPD building with inpatient surgical block. Shaded outdoor wait pavilion.'
                },
                'availability': {
                    'medicine_status': 'Available',
                    'bed_status': 'Available',
                    'staff_status': 'Available',
                    'average_wait_time': '15-25 minutes',
                    'updated_by': sys_admin
                },
                'services': [
                    ('Outpatient Department (OPD)', 'Available', 'Daily general & pediatric consultations.'),
                    ('24x7 Emergency Care', 'Available', 'Equipped with cardiac monitors & emergency defibrillator.'),
                    ('Labor & Delivery Room', 'Available', 'Special newborn care unit (SNCU) attached.'),
                    ('Diagnostic Pathology Lab', 'Available', 'Routine diagnostics and digital X-ray.'),
                ]
            },
            {
                'name': 'Sonapur Primary Health Centre (PHC)',
                'facility_type': 'PHC',
                'address': 'Guwahati-Shillong Highway Road, Sonapur',
                'village': 'Sonapur',
                'block': 'Dimoria',
                'district': 'Kamrup Metropolitan',
                'state': 'Assam',
                'pincode': '782402',
                'contact_number': '+91-361-2852233',
                'operating_hours': '8:30 AM - 3:30 PM OPD / 24x7 Normal Delivery',
                'description': 'Rural model PHC equipped with 6 inpatient beds, serving tribal and tea estate worker hamlets.',
                'latitude': 26.1158,
                'longitude': 91.9754,
                'accessibility': {
                    'ramp_available': True,
                    'wheelchair_accessible': False,
                    'accessible_toilet': False,
                    'parking_available': True,
                    'waiting_area': True,
                    'notes': 'Entrance ramp exists; internal doorways have raised wooden sills requiring leveling.'
                },
                'availability': {
                    'medicine_status': 'Limited',
                    'bed_status': 'Available',
                    'staff_status': 'Limited',
                    'average_wait_time': '30-45 minutes',
                    'updated_by': sys_admin
                },
                'services': [
                    ('Outpatient Department (OPD)', 'Available', 'Medical officer on duty Mon-Fri.'),
                    ('Maternal & Antenatal Care', 'Available', 'Weekly ANC ultrasound visits by mobile team.'),
                    ('Routine Child Immunization', 'Available', 'Village outreach sessions every Friday.'),
                    ('Essential Drug Pharmacy', 'Limited', 'Antibiotics available, pediatric iron drops out of stock.'),
                ]
            }
        ]

        created_facilities = []
        for fac_dict in facilities_data:
            acc_data = fac_dict.pop('accessibility')
            avail_data = fac_dict.pop('availability')
            serv_list = fac_dict.pop('services')

            facility, _ = Facility.objects.get_or_create(
                name=fac_dict['name'],
                defaults=fac_dict
            )
            created_facilities.append(facility)

            # Accessibility
            AccessibilityFeature.objects.update_or_create(
                facility=facility,
                defaults=acc_data
            )

            # Availability
            avail_data['facility'] = facility
            AvailabilityUpdate.objects.create(**avail_data)

            # Services
            for s_name, s_status, s_note in serv_list:
                s_obj = service_objs.get(s_name)
                if s_obj:
                    FacilityService.objects.update_or_create(
                        facility=facility,
                        service=s_obj,
                        defaults={'availability_status': s_status, 'notes': s_note}
                    )

        # Assign facility staff to their facilities
        staff_profile.assigned_facility = created_facilities[0]  # Rampur PHC
        staff_profile.save()

        staff2_profile.assigned_facility = created_facilities[1]  # Chandpur CHC
        staff2_profile.save()

        # 5. Demo Reports
        reports_seed = [
            {
                'citizen': citizen1,
                'facility': created_facilities[0],  # Rampur PHC
                'category': cat_objs['Medicine Shortage'],
                'description': 'Visited Rampur PHC for diabetes and blood pressure checkup. The pharmacy counter was out of Metformin and Amlodipine for the past two weeks. The pharmacist asked us to buy from a private medical store outside.',
                'incident_date': timezone.now().date() - timedelta(days=4),
                'status': ServiceReport.STATUS_IN_PROGRESS,
                'assigned_to': staff_user,
                'updates': [
                    ('Report submitted by citizen.', True, '', ServiceReport.STATUS_NEW, citizen1),
                    ('Report assigned to Medical Officer for verification of warehouse indents.', True, ServiceReport.STATUS_NEW, ServiceReport.STATUS_UNDER_REVIEW, health_admin),
                    ('Internal memo: Rampur drug store buffer stock arrived at district warehouse. Dispatch scheduled.', False, ServiceReport.STATUS_UNDER_REVIEW, ServiceReport.STATUS_IN_PROGRESS, health_admin),
                    ('Fresh batch of essential BP and diabetes medication dispatched from District Drug Store. Pharmacy restock expected by tomorrow.', True, ServiceReport.STATUS_UNDER_REVIEW, ServiceReport.STATUS_IN_PROGRESS, staff_user),
                ]
            },
            {
                'citizen': citizen1,
                'facility': created_facilities[0],  # Rampur PHC
                'category': cat_objs['Accessibility Barrier'],
                'description': 'Brought my elderly mother who is in a wheelchair. The handrail near the ramp entrance was loose and bent, making it difficult and unsafe to push the chair into the OPD lobby.',
                'incident_date': timezone.now().date() - timedelta(days=12),
                'status': ServiceReport.STATUS_RESOLVED,
                'assigned_to': staff_user,
                'updates': [
                    ('Report submitted by citizen.', True, '', ServiceReport.STATUS_NEW, citizen1),
                    ('Inspection carried out by hospital management committee. Handrail bolt replacement sanctioned.', True, ServiceReport.STATUS_NEW, ServiceReport.STATUS_IN_PROGRESS, staff_user),
                    ('Handrail repair completed and repainted. Firm anchor bolts installed to prevent vibration. Ramp is now safe for wheelchair use.', True, ServiceReport.STATUS_IN_PROGRESS, ServiceReport.STATUS_RESOLVED, staff_user),
                ]
            },
            {
                'citizen': citizen2,
                'facility': created_facilities[2],  # Kalyanpur Sub-Centre
                'category': cat_objs['Staff / Doctor Unavailable'],
                'description': 'Visited Kalyanpur Sub-Centre on Tuesday morning at 10:30 AM for child vaccination. The sub-centre was locked and no ANM or health worker was present. Five other village mothers were waiting outside.',
                'incident_date': timezone.now().date() - timedelta(days=2),
                'status': ServiceReport.STATUS_NEW,
                'assigned_to': None,
                'updates': [
                    ('Report submitted by citizen.', True, '', ServiceReport.STATUS_NEW, citizen2),
                ]
            },
            {
                'citizen': citizen2,
                'facility': created_facilities[3],  # Shivpuri District Hospital
                'category': cat_objs['Long Waiting Time'],
                'description': 'Waited for more than 3 hours in the ultrasound and radiology queue. Only one machine out of two was functioning, causing immense inconvenience to pregnant mothers who traveled from rural blocks.',
                'incident_date': timezone.now().date() - timedelta(days=6),
                'status': ServiceReport.STATUS_UNDER_REVIEW,
                'assigned_to': health_admin,
                'updates': [
                    ('Report submitted by citizen.', True, '', ServiceReport.STATUS_NEW, citizen2),
                    ('Case forwarded to Chief Medical Officer & Hospital Superintendent for equipment calibration.', True, ServiceReport.STATUS_NEW, ServiceReport.STATUS_UNDER_REVIEW, health_admin),
                ]
            },
            {
                'citizen': citizen1,
                'facility': created_facilities[1],  # Chandpur CHC
                'category': cat_objs['Cleanliness & Sanitation'],
                'description': 'The public washroom near the casualty waiting area was waterlogged and lacked running water. Request immediate cleaning and plumbing check.',
                'incident_date': timezone.now().date() - timedelta(days=1),
                'status': ServiceReport.STATUS_NEW,
                'assigned_to': staff_user2,
                'updates': [
                    ('Report submitted by citizen.', True, '', ServiceReport.STATUS_NEW, citizen1),
                ]
            }
        ]

        for rep_dict in reports_seed:
            updates_list = rep_dict.pop('updates')
            report = ServiceReport.objects.create(**rep_dict)

            # Create notifications
            Notification.objects.create(
                user=report.citizen,
                title=f"Report #{report.reference_number} Registered",
                message=f"Your complaint regarding {report.facility.name} has been recorded.",
                is_read=True
            )

            # Add updates
            for msg, is_vis, old_st, new_st, author in updates_list:
                ReportUpdate.objects.create(
                    report=report,
                    updated_by=author,
                    message=msg,
                    is_visible_to_citizen=is_vis,
                    old_status=old_st,
                    new_status=new_st
                )

        # 6. Appointment Slots & Demo Appointments
        from datetime import time
        today = timezone.now().date()
        tomorrow = today + timedelta(days=1)
        day_after = today + timedelta(days=2)

        opd_service = service_objs.get('Outpatient Department (OPD)')
        maternal_service = service_objs.get('Maternal & Antenatal Care')

        # Slots for Rampur PHC
        slot1 = AppointmentSlot.objects.create(
            facility=created_facilities[0],
            service=opd_service,
            appointment_date=tomorrow,
            start_time=time(9, 0),
            end_time=time(11, 0),
            maximum_patients=10,
            booked_count=2,
            is_active=True
        )
        slot2 = AppointmentSlot.objects.create(
            facility=created_facilities[0],
            service=maternal_service,
            appointment_date=tomorrow,
            start_time=time(11, 30),
            end_time=time(13, 30),
            maximum_patients=8,
            booked_count=0,
            is_active=True
        )
        slot3 = AppointmentSlot.objects.create(
            facility=created_facilities[0],
            service=opd_service,
            appointment_date=day_after,
            start_time=time(9, 0),
            end_time=time(11, 0),
            maximum_patients=10,
            booked_count=0,
            is_active=True
        )

        # Slots for Chandpur CHC
        slot4 = AppointmentSlot.objects.create(
            facility=created_facilities[1],
            service=opd_service,
            appointment_date=tomorrow,
            start_time=time(10, 0),
            end_time=time(12, 30),
            maximum_patients=15,
            booked_count=1,
            is_active=True
        )

        # Appointments
        apt1 = Appointment.objects.create(
            citizen=citizen1,
            facility=created_facilities[0],
            service=opd_service,
            slot=slot1,
            token_number=1,
            status=Appointment.STATUS_CONFIRMED,
            citizen_notes='Follow-up consultation for seasonal allergy and cough.'
        )

        apt2 = Appointment.objects.create(
            citizen=citizen2,
            facility=created_facilities[0],
            service=opd_service,
            slot=slot1,
            token_number=2,
            status=Appointment.STATUS_CONFIRMED,
            citizen_notes='Routine health checkup.'
        )

        apt3 = Appointment.objects.create(
            citizen=citizen1,
            facility=created_facilities[1],
            service=opd_service,
            slot=slot4,
            token_number=1,
            status=Appointment.STATUS_REQUESTED,
            citizen_notes='General OPD visit request.'
        )

        # Add notifications for appointments
        for apt in [apt1, apt2, apt3]:
            Notification.objects.create(
                user=apt.citizen,
                title=f"Appointment Confirmed (Token #{apt.token_number})",
                message=f"Your appointment at {apt.facility.name} on {apt.slot.appointment_date} has been scheduled. Token #{apt.token_number}."
            )

        self.stdout.write(self.style.SUCCESS("Sample data successfully populated!"))
        self.stdout.write(f"- Healthcare Facilities: {Facility.objects.count()}")
        self.stdout.write(f"- Services: {Service.objects.count()}")
        self.stdout.write(f"- Categories: {ReportCategory.objects.count()}")
        self.stdout.write(f"- Service Reports: {ServiceReport.objects.count()}")
        self.stdout.write(f"- Appointment Slots: {AppointmentSlot.objects.count()}")
        self.stdout.write(f"- Appointments: {Appointment.objects.count()}")
        self.stdout.write(f"- Demo Users: admin, health_admin, staff_rampur, staff_chandpur, citizen_rajesh, citizen_anita")
