from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [
    # This is the URL that Safaricom will call back. Make sure it's accessible from the internet (use Ngrok for local testing)
    path('mpesa-callback/', views.mpesa_callback, name='mpesa_callback'),
]