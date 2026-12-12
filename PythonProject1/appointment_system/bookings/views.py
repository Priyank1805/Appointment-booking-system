from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .decorators import admin_required
from .forms import AppointmentForm, LoginForm, RegistrationForm
from .models import Appointment

def home(request):
    return render(request, 'bookings/home.html')

def register_view(request):
    if request.method == 'POST':
        form = RegistrationForm(request.POST)

        if form.is_valid():
            try:
                with transaction.atomic():
                    user = form.save()

            except IntegrityError:
                if User.objects.filter(
                    username=form.cleaned_data['username']
                ).exists():
                    form.add_error(
                        'username',
                        'A user with that username already exists.'
                    )
                else:
                    raise

            else:
                login(request, user)
                return redirect('home')

    else:
        form = RegistrationForm()

    return render(request, 'bookings/register.html', {
        'form': form
    })


def login_view(request):
    if request.method == 'POST':
        form = LoginForm(request=request, data=request.POST)

        if form.is_valid():
            login(request, form.get_user())

            next_url = request.GET.get('next')

            if next_url and url_has_allowed_host_and_scheme(
                url=next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure()
            ):
                return redirect(next_url)

            return redirect('home')

    else:
        form = LoginForm(request=request)

    return render(request, 'bookings/login.html', {
        'form': form
    })


@require_POST
def logout_view(request):
    logout(request)
    return redirect('home')

@login_required
def book_appointment(request):
    if request.method == 'POST':
        form = AppointmentForm(request.POST)

        if form.is_valid():
            appointment = form.save(commit=False)
            appointment.user = request.user
            appointment.status = 'pending'

            try:
                with transaction.atomic():
                    appointment.save()

            except IntegrityError:
                if Appointment.objects.filter(
                    service=appointment.service,
                    date=appointment.date,
                    time=appointment.time,
                    status__in=['pending', 'confirmed']
                ).exists():
                    form.add_error(
                        None,
                        "This appointment slot is already booked. "
                        "Please select another date or time."
                    )
                else:
                    raise

            else:
                return redirect('my_appointments')

    else:
        form = AppointmentForm()

    return render(request, 'bookings/book_appointment.html', {
        'form': form
    })
@login_required
def my_appointments(request):
    appointments = Appointment.objects.filter(
        user=request.user
    ).order_by('-date')

    return render(request, 'bookings/my_appointments.html', {
        'appointments': appointments
    })
@login_required
@require_POST
def cancel_appointment(request, appointment_id):
    appointment = get_object_or_404(
        Appointment,
        id=appointment_id,
        user=request.user
    )

    Appointment.objects.filter(
        pk=appointment.pk,
        user=request.user,
        status__in=['pending', 'confirmed']
    ).update(status='cancelled')

    return redirect('my_appointments')

@admin_required
def admin_dashboard(request):
    appointments = Appointment.objects.all().order_by('-date')

    return render(request, 'bookings/admin_dashboard.html', {
        'appointments': appointments
    })


@admin_required
@require_POST
def confirm_appointment(request, appointment_id):
    appointment = get_object_or_404(Appointment, id=appointment_id)
    Appointment.objects.filter(
        pk=appointment.pk,
        status='pending'
    ).update(status='confirmed')

    return redirect('admin_dashboard')


@admin_required
@require_POST
def admin_cancel_appointment(request, appointment_id):
    appointment = get_object_or_404(Appointment, id=appointment_id)
    Appointment.objects.filter(
        pk=appointment.pk,
        status__in=['pending', 'confirmed']
    ).update(status='cancelled')

    return redirect('admin_dashboard')
