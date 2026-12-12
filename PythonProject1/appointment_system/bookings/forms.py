from django import forms
from django.utils import timezone
from datetime import datetime

from .models import Appointment


class AppointmentForm(forms.ModelForm):

    class Meta:
        model = Appointment
        fields = ['service', 'date', 'time']

        widgets = {
            'service': forms.Select(attrs={
                'class': 'form-control'
            }),
            'date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
            'time': forms.TimeInput(attrs={
                'type': 'time',
                'class': 'form-control'
            }),
        }

    def clean(self):
        cleaned_data = super().clean()

        service = cleaned_data.get('service')
        date = cleaned_data.get('date')
        time = cleaned_data.get('time')

        if date and time:
            appointment_datetime = datetime.combine(date, time)

            current_datetime = timezone.localtime().replace(
                tzinfo=None
            )

            if appointment_datetime <= current_datetime:
                raise forms.ValidationError(
                    "Please select a future date and time."
                )

        if service and date and time:
            existing_appointment = Appointment.objects.filter(
                service=service,
                date=date,
                time=time,
                status__in=['pending', 'confirmed']
            ).exists()

            if existing_appointment:
                raise forms.ValidationError(
                    "This appointment slot is already booked. "
                    "Please select another date or time."
                )

        return cleaned_data
