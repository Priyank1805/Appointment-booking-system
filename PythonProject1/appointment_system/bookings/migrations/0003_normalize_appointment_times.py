from django.db import migrations


def normalize_appointment_times(apps, schema_editor):
    Appointment = apps.get_model('bookings', 'Appointment')
    db_alias = schema_editor.connection.alias

    appointments = Appointment.objects.using(db_alias).all()

    for appointment in appointments:
        appointment.save(
            using=db_alias,
            update_fields=['time']
        )


class Migration(migrations.Migration):

    dependencies = [
        ('bookings', '0002_alter_appointment_time'),
    ]

    operations = [
        migrations.RunPython(
            normalize_appointment_times,
            reverse_code=migrations.RunPython.noop
        ),
    ]
