
# AppointEase - Appointment Booking System

## Overview

AppointEase is a web-based appointment booking and
management system built using Python and Django.

The application allows registered users to book,
view and cancel appointments, while staff members
can manage appointment requests through a dedicated
dashboard.

This project was developed to gain practical
experience in Python backend development, Django,
database relationships and web application development.

## Features

### Customer Features

- User registration, login and logout
- Duplicate username and password confirmation checks
- Book appointments by selecting a service, date and time
- View personal appointment history
- Cancel appointments
- Track pending, confirmed and cancelled appointments

### Staff Features

- Dedicated staff dashboard
- View all customer appointments
- Confirm pending appointments
- Cancel pending appointments
- Manage services through the Django admin panel

### Technical Features

- Django's built-in authentication system
- Authentication-protected customer views
- Staff-based access control
- Relational database models using Django ORM
- Reusable Django HTML templates
- Bootstrap-based user interface

## Tech Stack

| Technology | Purpose |
|------------|---------|
| Python | Programming language |
| Django 6.0.7 | Backend framework |
| SQLite | Database |
| Django ORM | Database operations |
| HTML | Web page structure |
| Bootstrap 5.3 | User interface styling |
| PyCharm | Development environment |

## Database Models

The application uses three primary models:

- User: Stores user account information using
  Django's built-in User model.
- Service: Stores service names, descriptions
  and durations.
- Appointment: Stores appointment dates, times,
  statuses and relationships with users and services.

Both User and Service have a one-to-many
relationship with Appointment.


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

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure the Django secret key

```bash
export DJANGO_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(64))')"
```

The secret key is stored in an environment variable
for the current terminal session.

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

Application: http://127.0.0.1:8000/

Admin panel: http://127.0.0.1:8000/admin/

### 9. Add services

Log in to the Django admin panel and create services
before booking appointments.


## Learning Outcomes

- Django Model-View-Template architecture
- Django models and foreign key relationships
- User authentication and authorization
- Database queries using Django ORM
- HTTP requests and form handling
- URL routing and template rendering
- Appointment status management

## Current Limitations

This is a local development and learning project.
It is not intended for production use.

Appointment conflict detection, comprehensive
server-side validation and automated tests
are not yet implemented.

## Future Improvements

- Prevent overlapping appointments
- Improve form validation
- Improve security configuration
- Add automated tests
- Add email notifications
- Develop REST APIs
- Deploy the application online

## Author

Priyank Gautam

GitHub: https://github.com/Priyank1805

