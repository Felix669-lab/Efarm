from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from cart.cart import cart
from .models import Order, OrderItem
from .forms import OrderCreateForm
# Import the function from the payments app
from payments.mpesa import initiate_stk_push  # <-- ADD THIS IMPORT


def order_create(request):
    # Get the current cart from the session
    cart_obj = cart(request)['cart']

    if request.method == 'POST':
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            # Create the order object but don't save to DB yet
            order = form.save(commit=False)

            # If the user is authenticated, link the order to them
            if request.user.is_authenticated:
                order.user = request.user

            # !!! LINK THE CART TO THE ORDER !!!
            order.cart = cart_obj  # <-- ADD THIS LINE

            # Save the order to the database
            order.save()



            # Create OrderItems from the CartItems
            for item in cart_obj.items.all():
                OrderItem.objects.create(
                    order=order,
                    product=item.product,
                    price=item.product.price,
                    quantity=item.quantity,
                )

            # !!! CRITICAL STEP: INITIATE MPESA PAYMENT !!!
            # This function will handle the STK push to the phone number provided
            phone_number = order.phone_number
            amount = cart_obj.get_total_price()
            success, response = initiate_stk_push(phone_number, amount, order.id)

            if success:
                # --- IMPORTANT CHANGE: DO NOT CLEAR THE CART HERE ---
                # We have only initiated the payment, not confirmed it.
                # The cart will be cleared later in the MPesa callback view (payments/views.py)
                # when the payment is actually successful.

                # You can save the checkout ID if you need to query the status later,
                # but it's not strictly necessary for the basic flow.
                # order.mpesa_checkout_id = response['CheckoutRequestID']
                # order.save()

                # Store the order ID in the session for the account creation step
                request.session['recent_order_id'] = order.id
                # Redirect to a waiting/confirmation page
                return redirect('orders:order_pending', order_id=order.id)
            else:
                # Payment initiation failed
                messages.error(request, f"Payment initiation failed. Please try again. Error: {response}")
                # Delete the order since it can't be paid for?
                order.delete()
                return render(request, 'orders/create.html', {'cart': cart_obj, 'form': form})

    else:
        # Pre-fill the form for logged-in users
        if request.user.is_authenticated:
            initial_data = {
                'first_name': request.user.first_name,
                'last_name': request.user.last_name,
                'email': request.user.email,
            }
            form = OrderCreateForm(initial=initial_data)
        else:
            form = OrderCreateForm()

    return render(request, 'orders/create.html', {'cart': cart_obj, 'form': form})

def order_pending(request, order_id):
    """Display a page telling the user to complete the payment on their phone."""
    order = get_object_or_404(Order, id=order_id)
    return render(request, 'orders/pending.html', {'order': order})


def order_confirm_payment(request, order_id):
    """This view will be called by the M-Pesa callback URL (webhook) to confirm payment."""
    # This is a placeholder. The real logic will be in the payments app.
    order = get_object_or_404(Order, id=order_id)
    # This would be triggered by an M-Pesa API callback, not a user visit.
    # For now, we'll simulate a success for testing.
    order.paid = True
    order.mpesa_code = "SIMULATED_MPESA_CODE_123"
    order.save()

    # Clear the cart session
    if 'cart_id' in request.session:
        del request.session['cart_id']

    messages.success(request, f"Payment confirmed successfully! Your order #{order.id} is being processed.")
    return redirect('orders:order_success', order_id=order.id)


def order_success(request, order_id):
    """Display the final success page and the option to create an account."""
    order = get_object_or_404(Order, id=order_id)

    # Check if this guest order can be turned into an account
    # 1. Order must not already be linked to a user
    # 2. A user must not already exist with the order's email
    can_create_account = (not order.user and
                          not User.objects.filter(email=order.email).exists())

    return render(request, 'orders/success.html', {
        'order': order,
        'can_create_account': can_create_account
    })
