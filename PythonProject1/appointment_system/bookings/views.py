from django.shortcuts import render, redirect, get_object_or_404
from django.utils.http import url_has_allowed_host_and_scheme
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.views.decorators.http import require_POST
from .forms import AppointmentForm
from django.db import IntegrityError, transaction

def home(request):
    return render(request, 'bookings/home.html')

def register_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        email = request.POST['email']
        password1 = request.POST['password1']
        password2 = request.POST['password2']

        if password1 != password2:
            return render(request, 'bookings/register.html', {'error':'Passwords do not match!'})
        if User.objects.filter(username=username).exists():
            return render(request, 'bookings/register.html', {'error': 'Username already taken!'})
        user = User.objects.create_user(username=username, email=email, password=password1)

        login(request, user)

        return redirect('home')
    return render(request, 'bookings/register.html')


def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)

            next_url = request.GET.get('next')

            if next_url and url_has_allowed_host_and_scheme(
                url=next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure()
            ):
                return redirect(next_url)

            return redirect('home')

        else:
            return render(request, 'bookings/login.html', {
                'error': 'Wrong username or password!'
            })

    return render(request, 'bookings/login.html')

@require_POST
def logout_view(request):
    logout(request)
    return redirect('home')

from django.contrib.auth.decorators import login_required
from .models import Service, Appointment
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
    appointment.status = 'cancelled'
    appointment.save()

    return redirect('my_appointments')
from django.contrib.auth.decorators import user_passes_test
def is_admin(user):
    return user.is_staff
@user_passes_test(is_admin)
def admin_dashboard(request):
    appointments = Appointment.objects.all().order_by('-date')

    return render(request, 'bookings/admin_dashboard.html', {
        'appointments': appointments
    })


@user_passes_test(is_admin)
@require_POST
def confirm_appointment(request, appointment_id):
    appointment = get_object_or_404(Appointment, id=appointment_id)
    appointment.status = 'confirmed'
    appointment.save()

    return redirect('admin_dashboard')


@user_passes_test(is_admin)
@require_POST
def admin_cancel_appointment(request, appointment_id):
    appointment = get_object_or_404(Appointment, id=appointment_id)
    appointment.status = 'cancelled'
    appointment.save()

    return redirect('admin_dashboard')
