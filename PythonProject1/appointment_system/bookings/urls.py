from django.urls import path
from . import views

from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register', views.register_view, name='register'),
    path('login', views.login_view, name='login'),
    path('logout', views.logout_view, name='logout'),
    path('book', views.book_appointment, name='book_appointment'),
    path('my-appointments', views.my_appointments, name='my_appointments'),
    path('cancel/<int:appointment_id>', views.cancel_appointment, name='cancel_appointment'),
    path('admin-dashboard', views.admin_dashboard, name='admin_dashboard'),
    path('confirm/<int:appointment_id>', views.confirm_appointment, name='confirm_appointment'),
    path('admin-cancel/<int:appointment_id>', views.admin_cancel_appointment, name='admin_cancel_appointment'),
]

