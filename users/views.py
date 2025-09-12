from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.models import User
from django.contrib.auth import login
from orders.models import Order


def create_account_from_order(request):
    """
    View to create a user account after a successful guest order.
    This is the 'Magic Step'.
    """
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')

        # Basic validation
        if not email or not password:
            messages.error(request, "Email and password are required.")
            return redirect('orders:order_success', order_id=request.session.get('recent_order_id'))

        # Check if a user with this email already exists
        if User.objects.filter(email=email).exists():
            messages.error(request, "An account with this email already exists. Please log in instead.")
            return redirect('users:login')

        # Create the new user
        # Username can be the email or a part of it
        username = email.split('@')[0]  # Simple way to generate a username
        # Ensure the username is unique
        counter = 1
        original_username = username
        while User.objects.filter(username=username).exists():
            username = f"{original_username}{counter}"
            counter += 1

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )
        # You can add first/last name if you collected them in the order form
        # user.first_name = first_name
        # user.last_name = last_name
        # user.save()

        # !!! THE CRITICAL STEP: ATTACH OLD ORDERS !!!
        # Find all guest orders with this email and attach them to the new user
        guest_orders = Order.objects.filter(user__isnull=True, email=email, paid=True)
        for order in guest_orders:
            order.user = user
            order.save()

        # Log the user in automatically
        login(request, user)

        messages.success(request,
                         "Your account has been created successfully! Your order history has been linked to your account.")
        return redirect('users:profile')  # Redirect to a profile page

    # If someone tries to GET this page, redirect them away
    messages.info(request, "Please create an account from the order success page.")
    return redirect('products:product_list')