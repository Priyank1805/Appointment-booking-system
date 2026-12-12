from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta, time
from django.urls import reverse
from .models import Service, Appointment
from .forms import AppointmentForm
from django.db import IntegrityError, transaction

class AppointmentModelTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser",
            password="TestPassword123!"
        )

        self.service = Service.objects.create(
            name="General Consultation",
            description="Test consultation service",
            duration_minutes=30
        )

        self.future_date = (
            timezone.localdate() + timedelta(days=1)
        )

    def test_appointment_creation(self):
        appointment = Appointment.objects.create(
            user=self.user,
            service=self.service,
            date=self.future_date,
            time=time(10, 30)
        )

        self.assertEqual(appointment.user, self.user)
        self.assertEqual(appointment.service, self.service)
        self.assertEqual(appointment.date, self.future_date)
        self.assertEqual(appointment.time, time(10, 30))

    def test_default_appointment_status(self):
        appointment = Appointment.objects.create(
            user=self.user,
            service=self.service,
            date=self.future_date,
            time=time(11, 30)
        )

        self.assertEqual(appointment.status, "pending")

    def test_appointment_string_representation(self):
        appointment = Appointment.objects.create(
            user=self.user,
            service=self.service,
            date=self.future_date,
            time=time(12, 30)
        )

        self.assertEqual(
            str(appointment),
            "testuser - General Consultation"
        )
class AppointmentFormTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="formuser",
            password="TestPassword123!"
        )

        self.service = Service.objects.create(
            name="General Consultation",
            description="Test consultation service",
            duration_minutes=30
        )

        self.future_date = (
            timezone.localdate() + timedelta(days=1)
        )

        self.valid_data = {
            "service": self.service.pk,
            "date": self.future_date.isoformat(),
            "time": "10:30"
        }

    def test_valid_appointment_form(self):
        form = AppointmentForm(data=self.valid_data)

        self.assertTrue(form.is_valid(), form.errors)

    def test_past_appointment_rejected(self):
        data = self.valid_data.copy()

        data["date"] = (
            timezone.localdate() - timedelta(days=1)
        ).isoformat()

        form = AppointmentForm(data=data)

        self.assertFalse(form.is_valid())

        self.assertIn(
            "Please select a future date and time.",
            form.non_field_errors()
        )

    def test_pending_duplicate_rejected(self):
        Appointment.objects.create(
            user=self.user,
            service=self.service,
            date=self.future_date,
            time=time(10, 30),
            status="pending"
        )

        form = AppointmentForm(data=self.valid_data)

        self.assertFalse(form.is_valid())

        self.assertIn(
            "This appointment slot is already booked. "
            "Please select another date or time.",
            form.non_field_errors()
        )

    def test_confirmed_duplicate_rejected(self):
        Appointment.objects.create(
            user=self.user,
            service=self.service,
            date=self.future_date,
            time=time(10, 30),
            status="confirmed"
        )

        form = AppointmentForm(data=self.valid_data)

        self.assertFalse(form.is_valid())

        self.assertIn(
            "This appointment slot is already booked. "
            "Please select another date or time.",
            form.non_field_errors()
        )

    def test_cancelled_slot_can_be_rebooked(self):
        Appointment.objects.create(
            user=self.user,
            service=self.service,
            date=self.future_date,
            time=time(10, 30),
            status="cancelled"
        )

        form = AppointmentForm(data=self.valid_data)

        self.assertTrue(form.is_valid(), form.errors)

    def test_invalid_time_rejected(self):
        data = self.valid_data.copy()
        data["time"] = "25:99"

        form = AppointmentForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn("time", form.errors)

    def test_invalid_service_rejected(self):
        data = self.valid_data.copy()
        data["service"] = self.service.pk + 10000

        form = AppointmentForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn("service", form.errors)

class AppointmentConstraintTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="constraintuser",
            password="TestPassword123!"
        )

        self.other_user = User.objects.create_user(
            username="otheruser",
            password="TestPassword123!"
        )

        self.service = Service.objects.create(
            name="General Consultation",
            description="Test consultation service",
            duration_minutes=30
        )

        self.future_date = (
            timezone.localdate() + timedelta(days=1)
        )

        self.appointment_data = {
            "service": self.service,
            "date": self.future_date,
            "time": time(10, 30)
        }

    def test_database_rejects_pending_duplicate(self):
        Appointment.objects.create(
            user=self.user,
            status="pending",
            **self.appointment_data
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Appointment.objects.create(
                    user=self.other_user,
                    status="pending",
                    **self.appointment_data
                )

        self.assertEqual(Appointment.objects.count(), 1)

    def test_database_rejects_confirmed_duplicate(self):
        Appointment.objects.create(
            user=self.user,
            status="confirmed",
            **self.appointment_data
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Appointment.objects.create(
                    user=self.other_user,
                    status="pending",
                    **self.appointment_data
                )

        self.assertEqual(Appointment.objects.count(), 1)

    def test_database_allows_cancelled_slot_rebooking(self):
        Appointment.objects.create(
            user=self.user,
            status="cancelled",
            **self.appointment_data
        )

        appointment = Appointment.objects.create(
            user=self.other_user,
            status="pending",
            **self.appointment_data
        )

        self.assertEqual(appointment.status, "pending")
        self.assertEqual(Appointment.objects.count(), 2)

    def test_database_allows_different_time(self):
        Appointment.objects.create(
            user=self.user,
            status="pending",
            **self.appointment_data
        )

        data = self.appointment_data.copy()
        data["time"] = time(11, 30)

        Appointment.objects.create(
            user=self.other_user,
            status="pending",
            **data
        )

        self.assertEqual(Appointment.objects.count(), 2)

    def test_database_allows_different_service(self):
        Appointment.objects.create(
            user=self.user,
            status="pending",
            **self.appointment_data
        )

        other_service = Service.objects.create(
            name="Dental Checkup",
            description="Test dental service",
            duration_minutes=30
        )

        data = self.appointment_data.copy()
        data["service"] = other_service

        Appointment.objects.create(
            user=self.other_user,
            status="pending",
            **data
        )

        self.assertEqual(Appointment.objects.count(), 2)

class AuthenticationViewTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="authuser",
            email="auth@example.com",
            password="TestPassword123!"
        )

    def test_registration_page_loads(self):
        response = self.client.get(reverse("register"))

        self.assertEqual(response.status_code, 200)

    def test_successful_registration(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "newuser",
                "email": "new@example.com",
                "password1": "NewPassword123!",
                "password2": "NewPassword123!"
            }
        )

        self.assertRedirects(response, reverse("home"))

        user = User.objects.get(username="newuser")

        self.assertTrue(
            user.check_password("NewPassword123!")
        )

        self.assertEqual(
            self.client.session.get("_auth_user_id"),
            str(user.pk)
        )

    def test_registration_password_mismatch(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "newuser",
                "email": "new@example.com",
                "password1": "NewPassword123!",
                "password2": "DifferentPassword123!"
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            response.context["form"].has_error(
                "password2",
                code="password_mismatch"
            )
        )

        self.assertContains(
            response,
            "The two password fields didn’t match."
        )

        self.assertFalse(
            User.objects.filter(username="newuser").exists()
        )

    def test_duplicate_username_rejected(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "authuser",
                "email": "another@example.com",
                "password1": "NewPassword123!",
                "password2": "NewPassword123!"
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            response.context["form"].has_error(
                "username",
                code="unique"
            )
        )

        self.assertContains(
            response,
            "A user with that username already exists."
        )

        self.assertEqual(
            User.objects.filter(username="authuser").count(),
            1
        )

    def test_registration_weak_password_rejected(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "weakuser",
                "email": "weak@example.com",
                "password1": "123",
                "password2": "123"
            }
        )

        self.assertEqual(response.status_code, 200)

        form = response.context["form"]

        self.assertTrue(
            form.has_error(
                "password2",
                code="password_too_short"
            )
        )

        self.assertTrue(
            form.has_error(
                "password2",
                code="password_too_common"
            )
        )

        self.assertTrue(
            form.has_error(
                "password2",
                code="password_entirely_numeric"
            )
        )

        self.assertFalse(
            User.objects.filter(username="weakuser").exists()
        )

    def test_registration_invalid_email_rejected(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "emailuser",
                "email": "invalid-email",
                "password1": "SecurePass!7392",
                "password2": "SecurePass!7392"
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            response.context["form"].has_error(
                "email",
                code="invalid"
            )
        )

        self.assertFalse(
            User.objects.filter(username="emailuser").exists()
        )

    def test_registration_missing_fields_rejected(self):
        initial_count = User.objects.count()

        response = self.client.post(
            reverse("register"),
            {}
        )

        self.assertEqual(response.status_code, 200)

        form = response.context["form"]

        for field in [
            "username",
            "email",
            "password1",
            "password2"
        ]:
            self.assertTrue(
                form.has_error(field, code="required")
            )

        self.assertEqual(
            User.objects.count(),
            initial_count
        )

    def test_registration_invalid_username_rejected(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "invalid user!",
                "email": "valid@example.com",
                "password1": "SecurePass!7392",
                "password2": "SecurePass!7392"
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            response.context["form"].has_error(
                "username",
                code="invalid"
            )
        )

        self.assertFalse(
            User.objects.filter(
                username="invalid user!"
            ).exists()
        )

    def test_registration_similar_password_rejected(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "UniqueDemoUser7392",
                "email": "similar@example.com",
                "password1": "UniqueDemoUser7392",
                "password2": "UniqueDemoUser7392"
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            response.context["form"].has_error(
                "password2",
                code="password_too_similar"
            )
        )

        self.assertFalse(
            User.objects.filter(
                username="UniqueDemoUser7392"
            ).exists()
        )

    def test_failed_registration_does_not_login_user(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "faileduser",
                "email": "failed@example.com",
                "password1": "123",
                "password2": "123"
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertNotIn(
            "_auth_user_id",
            self.client.session
        )

        self.assertFalse(
            User.objects.filter(
                username="faileduser"
            ).exists()
        )

    def test_login_page_loads(self):
        response = self.client.get(reverse("login"))

        self.assertEqual(response.status_code, 200)

    def test_successful_login(self):
        response = self.client.post(
            reverse("login"),
            {
                "username": "authuser",
                "password": "TestPassword123!"
            }
        )

        self.assertRedirects(response, reverse("home"))

        self.assertEqual(
            self.client.session.get("_auth_user_id"),
            str(self.user.pk)
        )

    def test_invalid_login_rejected(self):
        response = self.client.post(
            reverse("login"),
            {
                "username": "authuser",
                "password": "WrongPassword"
            }
        )

        self.assertContains(
            response,
            "Wrong username or password!"
        )

        self.assertNotIn(
            "_auth_user_id",
            self.client.session
        )

    def test_login_redirects_to_requested_page(self):
        response = self.client.post(
            reverse("login") + "?next=" + reverse("book_appointment"),
            {
                "username": "authuser",
                "password": "TestPassword123!"
            }
        )

        self.assertRedirects(
            response,
            reverse("book_appointment")
        )

    def test_external_login_redirect_rejected(self):
        response = self.client.post(
            reverse("login") + "?next=https://example.com",
            {
                "username": "authuser",
                "password": "TestPassword123!"
            }
        )

        self.assertRedirects(response, reverse("home"))

    def test_login_missing_username_rejected(self):
        response = self.client.post(
            reverse("login"),
            {
                "password": "TestPassword123!"
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            response.context["form"].has_error(
                "username",
                code="required"
            )
        )

        self.assertNotIn(
            "_auth_user_id",
            self.client.session
        )

    def test_login_missing_password_rejected(self):
        response = self.client.post(
            reverse("login"),
            {
                "username": "authuser"
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            response.context["form"].has_error(
                "password",
                code="required"
            )
        )

        self.assertNotIn(
            "_auth_user_id",
            self.client.session
        )

    def test_login_empty_post_rejected(self):
        response = self.client.post(
            reverse("login"),
            {}
        )

        self.assertEqual(response.status_code, 200)

        form = response.context["form"]

        self.assertTrue(
            form.has_error("username", code="required")
        )

        self.assertTrue(
            form.has_error("password", code="required")
        )

        self.assertNotIn(
            "_auth_user_id",
            self.client.session
        )

    def test_login_nonexistent_username_rejected(self):
        response = self.client.post(
            reverse("login"),
            {
                "username": "nonexistent_user",
                "password": "TestPassword123!"
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            response.context["form"].has_error(
                "__all__",
                code="invalid_login"
            )
        )

        self.assertContains(
            response,
            "Wrong username or password!"
        )

        self.assertNotIn(
            "_auth_user_id",
            self.client.session
        )

    def test_login_inactive_account_rejected(self):
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])

        response = self.client.post(
            reverse("login"),
            {
                "username": "authuser",
                "password": "TestPassword123!"
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            response.context["form"].has_error(
                "__all__",
                code="invalid_login"
            )
        )

        self.assertContains(
            response,
            "Wrong username or password!"
        )

        self.assertNotIn(
            "_auth_user_id",
            self.client.session
        )

    def test_protocol_relative_login_redirect_rejected(self):
        response = self.client.post(
            reverse("login") + "?next=//example.com",
            {
                "username": "authuser",
                "password": "TestPassword123!"
            }
        )

        self.assertRedirects(
            response,
            reverse("home")
        )

        self.assertEqual(
            self.client.session.get("_auth_user_id"),
            str(self.user.pk)
        )

    def test_logout_requires_post(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("logout"))

        self.assertEqual(response.status_code, 405)

        self.assertIn(
            "_auth_user_id",
            self.client.session
        )

    def test_successful_logout(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse("logout"))

        self.assertRedirects(response, reverse("home"))

        self.assertNotIn(
            "_auth_user_id",
            self.client.session
        )
class AppointmentBookingViewTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="bookinguser",
            password="TestPassword123!"
        )

        self.service = Service.objects.create(
            name="General Consultation",
            description="Test consultation service",
            duration_minutes=30
        )

        self.future_date = (
            timezone.localdate() + timedelta(days=1)
        )

        self.valid_data = {
            "service": self.service.pk,
            "date": self.future_date.isoformat(),
            "time": "10:30"
        }

    def test_booking_requires_login(self):
        response = self.client.get(
            reverse("book_appointment")
        )

        self.assertRedirects(
            response,
            reverse("login") + "?next=" +
            reverse("book_appointment")
        )

    def test_authenticated_booking_page_loads(self):
        self.client.force_login(self.user)

        response = self.client.get(
            reverse("book_appointment")
        )

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(
            response,
            "bookings/book_appointment.html"
        )

        self.assertIsInstance(
            response.context["form"],
            AppointmentForm
        )

    def test_successful_appointment_booking(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("book_appointment"),
            self.valid_data
        )

        self.assertRedirects(
            response,
            reverse("my_appointments")
        )

        appointment = Appointment.objects.get(
            user=self.user
        )

        self.assertEqual(appointment.service, self.service)
        self.assertEqual(appointment.date, self.future_date)
        self.assertEqual(appointment.time, time(10, 30))
        self.assertEqual(appointment.status, "pending")

    def test_past_appointment_booking_rejected(self):
        self.client.force_login(self.user)

        data = self.valid_data.copy()

        data["date"] = (
            timezone.localdate() - timedelta(days=1)
        ).isoformat()

        response = self.client.post(
            reverse("book_appointment"),
            data
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "Please select a future date and time."
        )

        self.assertEqual(Appointment.objects.count(), 0)

    def test_duplicate_booking_rejected(self):
        self.client.force_login(self.user)

        Appointment.objects.create(
            user=self.user,
            service=self.service,
            date=self.future_date,
            time=time(10, 30),
            status="confirmed"
        )

        response = self.client.post(
            reverse("book_appointment"),
            self.valid_data
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            "This appointment slot is already booked."
        )

        self.assertEqual(Appointment.objects.count(), 1)

    def test_cancelled_slot_rebooking(self):
        self.client.force_login(self.user)

        Appointment.objects.create(
            user=self.user,
            service=self.service,
            date=self.future_date,
            time=time(10, 30),
            status="cancelled"
        )

        response = self.client.post(
            reverse("book_appointment"),
            self.valid_data
        )

        self.assertRedirects(
            response,
            reverse("my_appointments")
        )

        self.assertEqual(Appointment.objects.count(), 2)

        self.assertTrue(
            Appointment.objects.filter(
                user=self.user,
                service=self.service,
                date=self.future_date,
                time=time(10, 30),
                status="pending"
            ).exists()
        )

    def test_unauthenticated_booking_post_rejected(self):
        response = self.client.post(
            reverse("book_appointment"),
            self.valid_data
        )

        self.assertRedirects(
            response,
            reverse("login") + "?next=" +
            reverse("book_appointment")
        )

        self.assertEqual(Appointment.objects.count(), 0)

class AppointmentPermissionTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="alice",
            password="TestPassword123!"
        )

        self.other_user = User.objects.create_user(
            username="bob",
            password="TestPassword123!"
        )

        self.service = Service.objects.create(
            name="General Consultation",
            description="Test consultation service",
            duration_minutes=30
        )

        self.future_date = (
            timezone.localdate() + timedelta(days=1)
        )

        self.appointment = Appointment.objects.create(
            user=self.user,
            service=self.service,
            date=self.future_date,
            time=time(10, 30),
            status="pending"
        )

        self.other_appointment = Appointment.objects.create(
            user=self.other_user,
            service=self.service,
            date=self.future_date,
            time=time(11, 30),
            status="confirmed"
        )

    def test_my_appointments_requires_login(self):
        response = self.client.get(
            reverse("my_appointments")
        )

        self.assertRedirects(
            response,
            reverse("login") + "?next=" +
            reverse("my_appointments")
        )

    def test_user_only_sees_own_appointments(self):
        self.client.force_login(self.user)

        response = self.client.get(
            reverse("my_appointments")
        )

        self.assertEqual(response.status_code, 200)

        appointments = response.context["appointments"]

        self.assertIn(self.appointment, appointments)

        self.assertNotIn(
            self.other_appointment,
            appointments
        )

        self.assertEqual(appointments.count(), 1)

    def test_user_can_cancel_own_appointment(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse(
                "cancel_appointment",
                args=[self.appointment.pk]
            )
        )

        self.assertRedirects(
            response,
            reverse("my_appointments")
        )

        self.appointment.refresh_from_db()

        self.assertEqual(
            self.appointment.status,
            "cancelled"
        )

    def test_user_cannot_cancel_other_appointment(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse(
                "cancel_appointment",
                args=[self.other_appointment.pk]
            )
        )

        self.assertEqual(response.status_code, 404)

        self.other_appointment.refresh_from_db()

        self.assertEqual(
            self.other_appointment.status,
            "confirmed"
        )

    def test_cancellation_requires_post(self):
        self.client.force_login(self.user)

        response = self.client.get(
            reverse(
                "cancel_appointment",
                args=[self.appointment.pk]
            )
        )

        self.assertEqual(response.status_code, 405)

        self.appointment.refresh_from_db()

        self.assertEqual(
            self.appointment.status,
            "pending"
        )

    def test_unauthenticated_cancellation_rejected(self):
        cancel_url = reverse(
            "cancel_appointment",
            args=[self.appointment.pk]
        )

        response = self.client.post(cancel_url)

        self.assertRedirects(
            response,
            reverse("login") + "?next=" + cancel_url
        )

        self.appointment.refresh_from_db()

        self.assertEqual(
            self.appointment.status,
            "pending"
        )

    def test_nonexistent_appointment_returns_404(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse(
                "cancel_appointment",
                args=[999999]
            )
        )

        self.assertEqual(response.status_code, 404)

        self.assertEqual(Appointment.objects.count(), 2)

class AdminPermissionTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="regularuser",
            password="TestPassword123!"
        )

        self.admin = User.objects.create_user(
            username="staffuser",
            password="TestPassword123!",
            is_staff=True
        )

        self.service = Service.objects.create(
            name="General Consultation",
            description="Test consultation service",
            duration_minutes=30
        )

        self.future_date = (
            timezone.localdate() + timedelta(days=1)
        )

        self.appointment = Appointment.objects.create(
            user=self.user,
            service=self.service,
            date=self.future_date,
            time=time(10, 30),
            status="pending"
        )

        self.second_appointment = Appointment.objects.create(
            user=self.admin,
            service=self.service,
            date=self.future_date,
            time=time(11, 30),
            status="confirmed"
        )

    def test_guest_cannot_access_admin_dashboard(self):
        response = self.client.get(
            reverse("admin_dashboard")
        )

        self.assertRedirects(
            response,
            reverse("login") + "?next=" +
            reverse("admin_dashboard")
        )

    def test_regular_user_cannot_access_admin_dashboard(self):
        self.client.force_login(self.user)

        response = self.client.get(
            reverse("admin_dashboard")
        )

        self.assertEqual(response.status_code, 403)

    def test_staff_can_access_admin_dashboard(self):
        self.client.force_login(self.admin)

        response = self.client.get(
            reverse("admin_dashboard")
        )

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(
            response,
            "bookings/admin_dashboard.html"
        )

    def test_staff_can_view_all_appointments(self):
        self.client.force_login(self.admin)

        response = self.client.get(
            reverse("admin_dashboard")
        )

        appointments = response.context["appointments"]

        self.assertIn(self.appointment, appointments)
        self.assertIn(self.second_appointment, appointments)
        self.assertEqual(appointments.count(), 2)

    def test_staff_can_confirm_appointment(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse(
                "confirm_appointment",
                args=[self.appointment.pk]
            )
        )

        self.assertRedirects(
            response,
            reverse("admin_dashboard")
        )

        self.appointment.refresh_from_db()

        self.assertEqual(
            self.appointment.status,
            "confirmed"
        )

    def test_staff_can_cancel_appointment(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse(
                "admin_cancel_appointment",
                args=[self.appointment.pk]
            )
        )

        self.assertRedirects(
            response,
            reverse("admin_dashboard")
        )

        self.appointment.refresh_from_db()

        self.assertEqual(
            self.appointment.status,
            "cancelled"
        )

    def test_regular_user_cannot_confirm_appointment(self):
        self.client.force_login(self.user)

        confirm_url = reverse(
            "confirm_appointment",
            args=[self.appointment.pk]
        )

        response = self.client.post(confirm_url)

        self.assertEqual(response.status_code, 403)

        self.appointment.refresh_from_db()

        self.assertEqual(
            self.appointment.status,
            "pending"
        )

    def test_regular_user_cannot_use_admin_cancellation(self):
        self.client.force_login(self.user)

        cancel_url = reverse(
            "admin_cancel_appointment",
            args=[self.second_appointment.pk]
        )

        response = self.client.post(cancel_url)

        self.assertEqual(response.status_code, 403)

        self.second_appointment.refresh_from_db()

        self.assertEqual(
            self.second_appointment.status,
            "confirmed"
        )

    def test_confirmation_requires_post(self):
        self.client.force_login(self.admin)

        response = self.client.get(
            reverse(
                "confirm_appointment",
                args=[self.appointment.pk]
            )
        )

        self.assertEqual(response.status_code, 405)

        self.appointment.refresh_from_db()

        self.assertEqual(
            self.appointment.status,
            "pending"
        )

    def test_admin_cancellation_requires_post(self):
        self.client.force_login(self.admin)

        response = self.client.get(
            reverse(
                "admin_cancel_appointment",
                args=[self.appointment.pk]
            )
        )

        self.assertEqual(response.status_code, 405)

        self.appointment.refresh_from_db()

        self.assertEqual(
            self.appointment.status,
            "pending"
        )


    def test_guest_cannot_confirm_appointment(self):
        url = reverse(
            "confirm_appointment",
            args=[self.appointment.pk]
        )

        response = self.client.post(url)

        self.assertRedirects(
            response,
            reverse("login") + "?next=" + url
        )

        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.status, "pending")

    def test_guest_cannot_use_admin_cancellation(self):
        url = reverse(
            "admin_cancel_appointment",
            args=[self.appointment.pk]
        )

        response = self.client.post(url)

        self.assertRedirects(
            response,
            reverse("login") + "?next=" + url
        )

        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.status, "pending")

    def test_regular_user_get_confirmation_is_forbidden(self):
        self.client.force_login(self.user)

        response = self.client.get(
            reverse(
                "confirm_appointment",
                args=[self.appointment.pk]
            )
        )

        self.assertEqual(response.status_code, 403)

        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.status, "pending")

    def test_regular_user_get_admin_cancellation_is_forbidden(self):
        self.client.force_login(self.user)

        response = self.client.get(
            reverse(
                "admin_cancel_appointment",
                args=[self.second_appointment.pk]
            )
        )

        self.assertEqual(response.status_code, 403)

        self.second_appointment.refresh_from_db()
        self.assertEqual(
            self.second_appointment.status,
            "confirmed"
        )

    def test_staff_cannot_confirm_nonexistent_appointment(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse(
                "confirm_appointment",
                args=[999999]
            )
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(Appointment.objects.count(), 2)

    def test_staff_cannot_cancel_nonexistent_appointment(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse(
                "admin_cancel_appointment",
                args=[999999]
            )
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(Appointment.objects.count(), 2)

    def test_inactive_staff_cannot_access_admin_dashboard(self):
        self.client.force_login(self.admin)

        self.admin.is_active = False
        self.admin.save(update_fields=["is_active"])

        response = self.client.get(
            reverse("admin_dashboard")
        )

        self.assertRedirects(
            response,
            reverse("login") + "?next=" +
            reverse("admin_dashboard")
        )

    def test_revoked_staff_cannot_access_admin_dashboard(self):
        self.client.force_login(self.admin)

        self.admin.is_staff = False
        self.admin.save(update_fields=["is_staff"])

        response = self.client.get(
            reverse("admin_dashboard")
        )

        self.assertEqual(response.status_code, 403)


class CSRFSecurityTests(TestCase):

    def setUp(self):
        self.csrf_client = Client(
            enforce_csrf_checks=True
        )

        self.user = User.objects.create_user(
            username="csrfuser",
            password="TestPassword123!"
        )

        self.admin = User.objects.create_user(
            username="csrfadmin",
            password="TestPassword123!",
            is_staff=True
        )

        self.service = Service.objects.create(
            name="General Consultation",
            description="Test consultation service",
            duration_minutes=30
        )

        self.future_date = (
            timezone.localdate() + timedelta(days=1)
        )

        self.appointment = Appointment.objects.create(
            user=self.user,
            service=self.service,
            date=self.future_date,
            time=time(10, 30),
            status="pending"
        )

        self.valid_data = {
            "service": self.service.pk,
            "date": self.future_date.isoformat(),
            "time": "11:30"
        }

    def test_booking_without_csrf_token_rejected(self):
        self.csrf_client.force_login(self.user)

        response = self.csrf_client.post(
            reverse("book_appointment"),
            self.valid_data
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Appointment.objects.count(), 1)

    def test_cancellation_without_csrf_token_rejected(self):
        self.csrf_client.force_login(self.user)

        response = self.csrf_client.post(
            reverse(
                "cancel_appointment",
                args=[self.appointment.pk]
            )
        )

        self.assertEqual(response.status_code, 403)

        self.appointment.refresh_from_db()

        self.assertEqual(
            self.appointment.status,
            "pending"
        )

    def test_confirmation_without_csrf_token_rejected(self):
        self.csrf_client.force_login(self.admin)

        response = self.csrf_client.post(
            reverse(
                "confirm_appointment",
                args=[self.appointment.pk]
            )
        )

        self.assertEqual(response.status_code, 403)

        self.appointment.refresh_from_db()

        self.assertEqual(
            self.appointment.status,
            "pending"
        )

    def test_admin_cancellation_without_csrf_token_rejected(self):
        self.csrf_client.force_login(self.admin)

        response = self.csrf_client.post(
            reverse(
                "admin_cancel_appointment",
                args=[self.appointment.pk]
            )
        )

        self.assertEqual(response.status_code, 403)

        self.appointment.refresh_from_db()

        self.assertEqual(
            self.appointment.status,
            "pending"
        )

    def test_logout_without_csrf_token_rejected(self):
        self.csrf_client.force_login(self.user)

        response = self.csrf_client.post(
            reverse("logout")
        )

        self.assertEqual(response.status_code, 403)

        self.assertIn(
            "_auth_user_id",
            self.csrf_client.session
        )

    def test_booking_with_valid_csrf_token_succeeds(self):
        self.csrf_client.force_login(self.user)

        response = self.csrf_client.get(
            reverse("book_appointment")
        )

        self.assertEqual(response.status_code, 200)

        csrf_token = self.csrf_client.cookies[
            "csrftoken"
        ].value

        data = self.valid_data.copy()
        data["csrfmiddlewaretoken"] = csrf_token

        response = self.csrf_client.post(
            reverse("book_appointment"),
            data
        )

        self.assertRedirects(
            response,
            reverse("my_appointments")
        )

        self.assertEqual(Appointment.objects.count(), 2)

        self.assertTrue(
            Appointment.objects.filter(
                user=self.user,
                service=self.service,
                date=self.future_date,
                time=time(11, 30),
                status="pending"
            ).exists()
        )


class AppointmentStatusTransitionTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="transitionuser",
            password="TestPassword123!"
        )

        self.staff = User.objects.create_user(
            username="transitionadmin",
            password="TestPassword123!",
            is_staff=True
        )

        self.service = Service.objects.create(
            name="General Consultation",
            description="Test consultation service",
            duration_minutes=30
        )

        self.appointment = Appointment.objects.create(
            user=self.user,
            service=self.service,
            date=timezone.localdate() + timedelta(days=1),
            time=time(10, 30),
            status="pending"
        )

    def test_pending_appointment_can_be_confirmed(self):
        self.client.force_login(self.staff)

        response = self.client.post(
            reverse(
                "confirm_appointment",
                args=[self.appointment.pk]
            )
        )

        self.assertRedirects(
            response,
            reverse("admin_dashboard")
        )

        self.appointment.refresh_from_db()

        self.assertEqual(
            self.appointment.status,
            "confirmed"
        )

    def test_repeated_confirmation_is_safe(self):
        self.appointment.status = "confirmed"
        self.appointment.save(update_fields=["status"])

        self.client.force_login(self.staff)

        response = self.client.post(
            reverse(
                "confirm_appointment",
                args=[self.appointment.pk]
            )
        )

        self.assertRedirects(
            response,
            reverse("admin_dashboard")
        )

        self.appointment.refresh_from_db()

        self.assertEqual(
            self.appointment.status,
            "confirmed"
        )

    def test_cancelled_appointment_cannot_be_confirmed(self):
        self.appointment.status = "cancelled"
        self.appointment.save(update_fields=["status"])

        self.client.force_login(self.staff)

        response = self.client.post(
            reverse(
                "confirm_appointment",
                args=[self.appointment.pk]
            )
        )

        self.assertRedirects(
            response,
            reverse("admin_dashboard")
        )

        self.appointment.refresh_from_db()

        self.assertEqual(
            self.appointment.status,
            "cancelled"
        )

    def test_cancelled_appointment_cannot_reclaim_rebooked_slot(self):
        self.appointment.status = "cancelled"
        self.appointment.save(update_fields=["status"])

        other_user = User.objects.create_user(
            username="replacementuser",
            password="TestPassword123!"
        )

        replacement = Appointment.objects.create(
            user=other_user,
            service=self.service,
            date=self.appointment.date,
            time=self.appointment.time,
            status="pending"
        )

        self.client.force_login(self.staff)

        response = self.client.post(
            reverse(
                "confirm_appointment",
                args=[self.appointment.pk]
            )
        )

        self.assertRedirects(
            response,
            reverse("admin_dashboard")
        )

        self.appointment.refresh_from_db()
        replacement.refresh_from_db()

        self.assertEqual(
            self.appointment.status,
            "cancelled"
        )

        self.assertEqual(
            replacement.status,
            "pending"
        )

        self.assertEqual(
            Appointment.objects.filter(
                service=self.service,
                date=self.appointment.date,
                time=self.appointment.time,
                status__in=["pending", "confirmed"]
            ).count(),
            1
        )

    def test_admin_can_cancel_confirmed_appointment(self):
        self.appointment.status = "confirmed"
        self.appointment.save(update_fields=["status"])

        self.client.force_login(self.staff)

        response = self.client.post(
            reverse(
                "admin_cancel_appointment",
                args=[self.appointment.pk]
            )
        )

        self.assertRedirects(
            response,
            reverse("admin_dashboard")
        )

        self.appointment.refresh_from_db()

        self.assertEqual(
            self.appointment.status,
            "cancelled"
        )

    def test_repeated_admin_cancellation_is_safe(self):
        self.appointment.status = "cancelled"
        self.appointment.save(update_fields=["status"])

        self.client.force_login(self.staff)

        response = self.client.post(
            reverse(
                "admin_cancel_appointment",
                args=[self.appointment.pk]
            )
        )

        self.assertRedirects(
            response,
            reverse("admin_dashboard")
        )

        self.appointment.refresh_from_db()

        self.assertEqual(
            self.appointment.status,
            "cancelled"
        )

    def test_user_can_cancel_confirmed_appointment(self):
        self.appointment.status = "confirmed"
        self.appointment.save(update_fields=["status"])

        self.client.force_login(self.user)

        response = self.client.post(
            reverse(
                "cancel_appointment",
                args=[self.appointment.pk]
            )
        )

        self.assertRedirects(
            response,
            reverse("my_appointments")
        )

        self.appointment.refresh_from_db()

        self.assertEqual(
            self.appointment.status,
            "cancelled"
        )

    def test_repeated_user_cancellation_is_safe(self):
        self.appointment.status = "cancelled"
        self.appointment.save(update_fields=["status"])

        self.client.force_login(self.user)

        response = self.client.post(
            reverse(
                "cancel_appointment",
                args=[self.appointment.pk]
            )
        )

        self.assertRedirects(
            response,
            reverse("my_appointments")
        )

        self.appointment.refresh_from_db()

        self.assertEqual(
            self.appointment.status,
            "cancelled"
        )



class DjangoAdminIntegrationTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.admin_user = User.objects.create_superuser(
            username="integrationadmin",
            email="admin@example.com",
            password="TestPassword123!"
        )

        cls.customer = User.objects.create_user(
            username="integrationcustomer",
            password="TestPassword123!"
        )

        cls.service = Service.objects.create(
            name="General Consultation",
            description="Test consultation service",
            duration_minutes=30
        )

        cls.appointment = Appointment.objects.create(
            user=cls.customer,
            service=cls.service,
            date=timezone.localdate() + timedelta(days=1),
            time=time(10, 30),
            status="cancelled"
        )

    def setUp(self):
        self.client.force_login(self.admin_user)

    def test_admin_can_view_appointment_list(self):
        response = self.client.get(
            reverse("admin:bookings_appointment_changelist")
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            self.customer.username
        )

    def test_admin_can_view_appointment_details(self):
        response = self.client.get(
            reverse(
                "admin:bookings_appointment_change",
                args=[self.appointment.pk]
            )
        )

        self.assertEqual(response.status_code, 200)

    def test_admin_cannot_access_appointment_add_page(self):
        response = self.client.get(
            reverse("admin:bookings_appointment_add")
        )

        self.assertEqual(response.status_code, 403)

    def test_admin_cannot_create_appointment(self):
        initial_count = Appointment.objects.count()

        response = self.client.post(
            reverse("admin:bookings_appointment_add"),
            {
                "user": self.customer.pk,
                "service": self.service.pk,
                "date": self.appointment.date.isoformat(),
                "time": "11:30:00",
                "status": "pending"
            }
        )

        self.assertEqual(response.status_code, 403)

        self.assertEqual(
            Appointment.objects.count(),
            initial_count
        )

    def test_admin_cannot_modify_appointment(self):
        response = self.client.post(
            reverse(
                "admin:bookings_appointment_change",
                args=[self.appointment.pk]
            ),
            {
                "user": self.customer.pk,
                "service": self.service.pk,
                "date": self.appointment.date.isoformat(),
                "time": "10:30:00",
                "status": "confirmed",
                "_save": "Save"
            }
        )

        self.assertEqual(response.status_code, 403)

        self.appointment.refresh_from_db()

        self.assertEqual(
            self.appointment.status,
            "cancelled"
        )

    def test_admin_cannot_access_appointment_delete_page(self):
        response = self.client.get(
            reverse(
                "admin:bookings_appointment_delete",
                args=[self.appointment.pk]
            )
        )

        self.assertEqual(response.status_code, 403)

    def test_admin_cannot_delete_appointment(self):
        response = self.client.post(
            reverse(
                "admin:bookings_appointment_delete",
                args=[self.appointment.pk]
            ),
            {
                "post": "yes"
            }
        )

        self.assertEqual(response.status_code, 403)

        self.assertTrue(
            Appointment.objects.filter(
                pk=self.appointment.pk
            ).exists()
        )

    def test_admin_can_access_service_add_page(self):
        response = self.client.get(
            reverse("admin:bookings_service_add")
        )

        self.assertEqual(response.status_code, 200)


class DashboardActionVisibilityTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.customer = User.objects.create_user(
            username="visibilitycustomer",
            password="TestPassword123!"
        )

        cls.staff = User.objects.create_user(
            username="visibilityadmin",
            password="TestPassword123!",
            is_staff=True
        )

        cls.service = Service.objects.create(
            name="General Consultation",
            description="Test consultation service",
            duration_minutes=30
        )

        cls.future_date = (
            timezone.localdate() + timedelta(days=1)
        )

        cls.appointment = Appointment.objects.create(
            user=cls.customer,
            service=cls.service,
            date=cls.future_date,
            time=time(10, 30),
            status="pending"
        )

    def test_admin_pending_appointment_shows_both_actions(self):
        self.client.force_login(self.staff)

        response = self.client.get(
            reverse("admin_dashboard")
        )

        confirm_url = reverse(
            "confirm_appointment",
            args=[self.appointment.pk]
        )

        cancel_url = reverse(
            "admin_cancel_appointment",
            args=[self.appointment.pk]
        )

        self.assertContains(
            response,
            f'action="{confirm_url}"'
        )

        self.assertContains(
            response,
            f'action="{cancel_url}"'
        )

    def test_admin_confirmed_appointment_shows_only_cancel(self):
        self.appointment.status = "confirmed"
        self.appointment.save(update_fields=["status"])

        self.client.force_login(self.staff)

        response = self.client.get(
            reverse("admin_dashboard")
        )

        confirm_url = reverse(
            "confirm_appointment",
            args=[self.appointment.pk]
        )

        cancel_url = reverse(
            "admin_cancel_appointment",
            args=[self.appointment.pk]
        )

        self.assertNotContains(
            response,
            f'action="{confirm_url}"'
        )

        self.assertContains(
            response,
            f'action="{cancel_url}"'
        )

    def test_admin_cancelled_appointment_shows_no_actions(self):
        self.appointment.status = "cancelled"
        self.appointment.save(update_fields=["status"])

        self.client.force_login(self.staff)

        response = self.client.get(
            reverse("admin_dashboard")
        )

        confirm_url = reverse(
            "confirm_appointment",
            args=[self.appointment.pk]
        )

        cancel_url = reverse(
            "admin_cancel_appointment",
            args=[self.appointment.pk]
        )

        self.assertNotContains(
            response,
            f'action="{confirm_url}"'
        )

        self.assertNotContains(
            response,
            f'action="{cancel_url}"'
        )

    def test_customer_pending_appointment_shows_cancel(self):
        self.client.force_login(self.customer)

        response = self.client.get(
            reverse("my_appointments")
        )

        cancel_url = reverse(
            "cancel_appointment",
            args=[self.appointment.pk]
        )

        self.assertContains(
            response,
            f'action="{cancel_url}"'
        )

    def test_customer_confirmed_appointment_shows_cancel(self):
        self.appointment.status = "confirmed"
        self.appointment.save(update_fields=["status"])

        self.client.force_login(self.customer)

        response = self.client.get(
            reverse("my_appointments")
        )

        cancel_url = reverse(
            "cancel_appointment",
            args=[self.appointment.pk]
        )

        self.assertContains(
            response,
            f'action="{cancel_url}"'
        )

    def test_customer_cancelled_appointment_hides_cancel(self):
        self.appointment.status = "cancelled"
        self.appointment.save(update_fields=["status"])

        self.client.force_login(self.customer)

        response = self.client.get(
            reverse("my_appointments")
        )

        cancel_url = reverse(
            "cancel_appointment",
            args=[self.appointment.pk]
        )

        self.assertNotContains(
            response,
            f'action="{cancel_url}"'
        )

    def test_customer_cannot_see_other_users_cancel_action(self):
        other_appointment = Appointment.objects.create(
            user=self.staff,
            service=self.service,
            date=self.future_date,
            time=time(11, 30),
            status="pending"
        )

        self.client.force_login(self.customer)

        response = self.client.get(
            reverse("my_appointments")
        )

        own_cancel_url = reverse(
            "cancel_appointment",
            args=[self.appointment.pk]
        )

        other_cancel_url = reverse(
            "cancel_appointment",
            args=[other_appointment.pk]
        )

        self.assertContains(
            response,
            f'action="{own_cancel_url}"'
        )

        self.assertNotContains(
            response,
            f'action="{other_cancel_url}"'
        )

    def test_empty_dashboard_contains_booking_link(self):
        self.client.force_login(self.staff)

        response = self.client.get(
            reverse("my_appointments")
        )

        booking_url = reverse("book_appointment")

        self.assertContains(
            response,
            "You have no appointments yet."
        )

        self.assertContains(
            response,
            f'<a href="{booking_url}">Book one now!</a>',
            html=True
        )
