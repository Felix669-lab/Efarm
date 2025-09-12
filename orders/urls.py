from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    path('create/', views.order_create, name='order_create'),
    path('pending/<int:order_id>/', views.order_pending, name='order_pending'),
    path('confirm/<int:order_id>/', views.order_confirm_payment, name='order_confirm_payment'), # This will be called by MPesa
    path('success/<int:order_id>/', views.order_success, name='order_success'),
]