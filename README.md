# Public Healthcare Access & Quality Portal

A responsive Django web application designed to enhance the accessibility, transparency, and service quality of public healthcare facilities across rural and underserved districts in India.

---

## 🌟 Key Features

### 1. Public Facility Discovery
- Search healthcare facilities by name, village, block, district, or PIN code.
- Filter facilities by tier: **Sub-Centre (Health & Wellness)**, **Primary Health Centre (PHC)**, **Community Health Centre (CHC)**, **District Hospital**, or **Government Hospital**.
- Detailed facility profiles including contact numbers, operating hours, GPS coordinates, comprehensive services list, physical accessibility provisions, and live availability updates.
- Prominent non-emergency disclaimer with official emergency helpline numbers (108 / 102).

### 2. Physical Accessibility & Live Availability Tracking
- Explicit tracking of barrier-free infrastructure: wheelchair ramps, accessible restrooms, designated parking, and shaded waiting areas.
- Real-time stock status for essential medicines, inpatient/emergency beds, duty healthcare staff attendance, and estimated OPD wait times.

### 3. Citizen Grievance & Quality Redressal
- Citizens submit complaints across standardized categories (Medicine Shortage, Staff Unavailable, Long Waiting Time, Cleanliness, Infrastructure Deficiency, Accessibility Barrier, Diagnostic Service Unavailable).
- Auto-generated unique reference numbers (e.g. `PHA-YYYYMMDD-XXXXXX`).
- Real-time resolution timeline with staff remarks, status changes, and notifications.
- Option to attach photo evidence (validated for image integrity, extension, and file size).
- Strict privacy adherence: **zero collection of Aadhaar numbers, prescriptions, or personal medical diagnoses**.

### 4. Appointment Booking & Token Management
- **Citizen Booking**: Logged-in citizens can book an appointment at any public healthcare facility for a specific clinical service.
- **Sequential Token Numbers**: Tokens are automatically generated sequentially (`Token #1`, `Token #2`, ...) for each facility and date.
- **Automated Capacity Enforcement**: Time slots enforce maximum patient capacities, preventing overbooking.
- **Citizen Privacy & Self-Cancellation**: Citizens view and cancel only their own future scheduled appointments.
- **Facility Staff & Admin Token Desk**: Authorized staff view daily patient queues, update appointment status (`Confirmed`, `Completed`, `Cancelled`), and configure time slots for their assigned facility. Administrators can manage slots across all district facilities.

### 5. In-App Notification System
- **Real-Time Notification Bell & Counter**: Dynamic bell in the navigation bar displaying live unread counts via a global context processor.
- **Automatic Triggers**: Generated automatically when a citizen's complaint status changes, when a citizen-visible update is posted, when an appointment is confirmed/cancelled/completed, or when an appointment time slot is rescheduled.
- **Direct Navigation Links**: Notifications link directly to the relevant grievance report (`/reports/<ref>/`) or appointment pass (`/appointments/<ref>/`).
- **Flexible Management**: Single-click "Mark as Read" per item and bulk "Mark All as Read".
- **Strict Privacy & Isolation**: Users only see their own notifications; internal staff notes are never leaked to citizens.

### 6. Role-Based Workspaces & Administrative Oversight
- **Citizen Desk**: Summary metrics, "My Reports" list with status filtering, "My Appointments", and live notifications.
- **Facility Staff Desk**: Manage assigned facility details, post live stock/wait-time updates, respond to facility reports, and manage daily patient tokens.
- **Health Administrator Console**: Key performance indicators (Total Facilities, Active Grievances, Resolved Reports), interactive Chart.js visualizations (complaints by category and status), district distributions, staff assignment, and cross-facility appointment management.

---

## 👥 User Roles & Demo Credentials

Sample data is pre-populated with ready-to-test accounts for all four user roles:

| Role | Username | Password | Permissions & Scope |
| :--- | :--- | :--- | :--- |
| **System Administrator** | `admin` | `admin123` | Full portal and Django Admin access (`/admin/`). |
| **Health Administrator** | `health_admin` | `admin123` | Supervision across all district facilities, analytics dashboard, report assignment, and status updates. |
| **Facility Staff** | `staff_rampur` | `staff123` | Manage assigned facility (`Rampur PHC`), update live stock & accessibility, post report responses. |
| **Facility Staff (CHC)**| `staff_chandpur` | `staff123` | Manage assigned facility (`Chandpur CHC`). |
| **Citizen (Verified)** | `citizen_rajesh` | `citizen123` | Submit and track own reports, view public updates and notifications. |
| **Citizen (Verified)** | `citizen_anita` | `citizen123` | Submit and track own reports. |

*Visitors can browse the facility directory, notices, and FAQs without logging in.*

---

## 🏗️ Project Architecture & Django Apps

```text
django-project/
├── accounts/          # User authentication, UserProfile, role definitions & permissions
├── facilities/        # Health facilities, services, accessibility features, availability updates
├── reports/           # Grievance reports, reference generator, file validation, notifications
├── appointments/     # Appointment slots, token generation, citizen bookings, staff desk
├── dashboard/         # Staff desk, Health admin console, Chart.js metrics, report reassignment
├── core/              # Homepage, FAQ & public notices, citizen charter, context processors
├── config/            # Django project settings, root URL routing, WSGI/ASGI
├── static/            # Custom CSS styling (calm healthcare blue/teal palette), JS assets
├── templates/         # Mobile-responsive Bootstrap 5 HTML templates
├── media/             # Uploaded report photo attachments
└── manage.py          # Django management script
```

---

## ⚙️ Setup & Running Instructions

### 1. Activate the Virtual Environment
```bash
source .venv/bin/activate
```

### 2. Apply Migrations
```bash
python manage.py migrate
```

### 3. Load Realistic Sample Data
Populates 6 diverse rural facilities (PHCs, CHCs, Sub-Centres, District Hospitals), 8 medical services, 7 complaint categories, 5 demo reports with timeline history, and demo accounts:
```bash
python manage.py load_sample_data
```

### 4. Run the Development Server
```bash
python manage.py runserver
```
Visit the application in your browser at `http://127.0.0.1:8000/`.

---

## 🧪 Running Unit Tests

The test suite covers user registration, role redirects, public directory search and filtering, report submission, image validation, appointment booking & capacity enforcement, automatic notifications, mark-as-read workflows, and permission protection across 27 automated tests:
```bash
python manage.py test
```

---

## 🔒 Security & Privacy Guarantees

- **CSRF Protection**: Applied to all forms and state-changing actions.
- **Strict Role-Based Isolation**: Citizens cannot inspect other citizens' reports; staff members cannot edit facilities other than their assigned health centre.
- **Internal Note Privacy**: Staff and administrator internal notes (`is_visible_to_citizen = False`) are strictly hidden from citizens and only rendered in staff/admin views.
- **Secure File Uploads**: Attached photos are inspected for magic bytes (JPEG, PNG, WebP) and restricted to a 5 MB file size limit to prevent arbitrary file upload vulnerabilities.
- **Zero Medical Record Storage**: Designed purely for public utility service quality and infrastructure governance.
