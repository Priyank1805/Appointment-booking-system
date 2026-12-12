# AppointEase — Appointment Booking System

![Python](https://img.shields.io/badge/Python-3.12-blue)
![Django](https://img.shields.io/badge/Django-6.0.7-green)
![Database](https://img.shields.io/badge/Database-SQLite-blue)
![Tests](https://img.shields.io/badge/Tests-100%20Passed-brightgreen)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-purple)

## Overview

AppointEase is a full-stack web application for appointment
booking and management, built using Python and Django.

Customers can register, book appointments, track their
appointment status and cancel bookings. Staff members can
manage appointments through a dedicated dashboard.

The project focuses on backend development, authentication,
authorization, database integrity and automated testing.

## Key Features

### Customer Features

- User registration with server-side validation
- Secure login and logout
- Password strength enforcement during registration
- Appointment booking by service, date and time
- Personal appointment dashboard
- Appointment cancellation
- Pending, confirmed and cancelled status tracking

### Administrator Features

- Dedicated staff dashboard
- View and manage customer appointments
- Confirm pending appointments
- Cancel pending or confirmed appointments
- Manage services through Django admin
- Search and filter appointment records
- Read-only appointment records in Django admin

### Security and Data Integrity

- Django's built-in authentication and password hashing
- Staff-based authorization using a reusable decorator
- HTTP 403 responses for unauthorized authenticated users
- Appointment ownership verification
- CSRF protection
- POST-only state-changing operations
- Safe post-login redirect validation
- Environment-based secret key configuration
- Server-side appointment validation
- Prevention of bookings in the past
- Database-level duplicate active slot protection
- Atomic booking transactions
- Controlled appointment status transitions
- Rebooking of cancelled appointment slots

## Application Screenshots

### Homepage

![Homepage](screenshots/home.png)

### Appointment Booking

![Appointment Booking](screenshots/booking.png)

### Customer Dashboard

![Customer Dashboard](screenshots/my-appointments.png)

### Administrator Dashboard

![Administrator Dashboard](screenshots/admin-dashboard.png)

## Technology Stack

| Technology | Purpose |
|------------|---------|
| Python 3.12 | Backend programming |
| Django 6.0.7 | Web framework |
| SQLite | Relational database |
| Django ORM | Database operations |
| HTML | Page structure |
| Bootstrap 5.3 | Responsive interface |
| Django TestCase | Automated testing |
| Git and GitHub | Version control |

## Application Architecture

The application follows Django's Model-View-Template
(MVT) architecture.

- Models: Database structure and integrity constraints
- Views: Application logic and HTTP request handling
- Templates: User interface and presentation
- Forms: Server-side input validation
- Decorators: Reusable access control
- Tests: Automated functionality and security verification

## Database Design

The application uses three primary models:

| Model | Responsibility |
|-------|----------------|
| User | Account information and authentication |
| Service | Service name, description and duration |
| Appointment | Customer, service, date, time and status |

Relationships:

- One User can have many Appointments.
- One Service can have many Appointments.
- Each Appointment belongs to one User and one Service.

A conditional database uniqueness constraint prevents
multiple active appointments for the same service,
date and start time.

Cancelled appointments do not block future bookings
for the same slot.

## Appointment Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Pending
    Pending --> Confirmed
    Pending --> Cancelled
    Confirmed --> Cancelled
    Cancelled --> [*]
```

Cancelled appointments cannot be confirmed again.
Customers must create a new booking if they wish
to reuse a cancelled appointment slot.

## Project Structure

```text
Appointment-booking-system/
├── PythonProject1/
│   └── appointment_system/
│       ├── appointment_system/
│       │   ├── settings.py
│       │   ├── urls.py
│       │   ├── asgi.py
│       │   └── wsgi.py
│       ├── bookings/
│       │   ├── migrations/
│       │   ├── templates/bookings/
│       │   ├── admin.py
│       │   ├── decorators.py
│       │   ├── forms.py
│       │   ├── models.py
│       │   ├── tests.py
│       │   ├── urls.py
│       │   └── views.py
│       └── manage.py
├── .gitignore
├── requirements.txt
└── README.md
```

## Installation and Setup

### Prerequisites

- Python 3.12 or newer
- Git
- pip

### 1. Clone the repository

```bash
git clone https://github.com/Priyank1805/Appointment-booking-system.git
cd Appointment-booking-system
```

### 2. Create a virtual environment

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure the secret key

Linux/macOS:

```bash
export DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(64))')"
```

Windows PowerShell:

```powershell
$env:DJANGO_SECRET_KEY = python -c "import secrets; print(secrets.token_urlsafe(64))"
```

The secret key is configured for the current terminal
session and must not be committed to version control.

### 5. Navigate to the Django project

```bash
cd PythonProject1/appointment_system
```

### 6. Apply database migrations

```bash
python manage.py migrate
```

### 7. Create an administrator account

```bash
python manage.py createsuperuser
```

### 8. Start the development server

```bash
python manage.py runserver
```

| Page | URL |
|------|-----|
| Homepage | http://127.0.0.1:8000/ |
| Registration | http://127.0.0.1:8000/register |
| Login | http://127.0.0.1:8000/login |
| Book Appointment | http://127.0.0.1:8000/book |
| My Appointments | http://127.0.0.1:8000/my-appointments |
| Staff Dashboard | http://127.0.0.1:8000/admin-dashboard |
| Django Admin | http://127.0.0.1:8000/admin/ |

### 9. Create sample services

Log in to Django admin using the administrator account.

Create sample services such as:

- General Consultation
- Dental Checkup

Register a separate customer account to test the
appointment booking workflow.

## Automated Testing

The project contains 100 automated tests covering
functionality, validation, authorization and security.

| Test Category | Tests |
|---------------|------:|
| Appointment models | 3 |
| Appointment form validation | 7 |
| Database integrity constraints | 5 |
| Authentication | 23 |
| Appointment booking | 7 |
| Customer permissions | 7 |
| Administrator permissions | 18 |
| CSRF protection | 6 |
| Appointment status transitions | 8 |
| Django admin integration | 8 |
| Dashboard action visibility | 8 |
| Total | 100 |

Run the complete test suite from the directory
containing manage.py:

```bash
python manage.py test bookings --verbosity=2
```

Latest verified result:

```text
Ran 100 tests in 57.095s

OK
```

All 100 tests passed on December 12, 2026.

Additional verification:

- Django system checks passed.
- No missing database migrations.
- Manual customer and administrator workflows verified.

## Learning Outcomes

This project provided practical experience with:

- Django Model-View-Template architecture
- Relational database design
- Django ORM and foreign key relationships
- Authentication and authorization
- Custom Python decorators
- Server-side form validation
- Database transactions and integrity constraints
- HTTP methods and response status codes
- Automated testing and regression testing
- Git version control and repository management

## Current Limitations

- The application is designed for local development
  and is not currently deployed publicly.
- Duplicate booking protection applies to identical
  service, date and start-time combinations.
- Duration-based overlapping appointment detection
  is not implemented.
- Simultaneous booking requests have not been
  comprehensively load-tested.
- Email notifications and REST APIs are not implemented.
- Production security configuration and authentication
  rate limiting require further work before public deployment.

Existing databases containing duplicate active slots
must resolve those conflicts before applying migration 0004.
Fresh installations do not require this additional step.

## Future Improvements

- Django REST Framework API
- PostgreSQL database integration
- Duration-based appointment scheduling
- Email notifications and reminders
- Production deployment
- Continuous integration

## Author

**Priyank Gautam**

Python Backend Development | Django | BCA Student

GitHub: https://github.com/Priyank1805
