from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponse
from django.conf import settings
import json
from .models import MpesaTransaction
from orders.models import Order


@csrf_exempt  # This disables CSRF protection for this view (necessary for external callbacks)
def mpesa_callback(request):
    """
    This view is called by the Safaricom API to confirm the payment result.
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            print("MPesa Callback Received:", data)  # Crucial for debugging

            # Extract the main body of the callback
            stk_callback = data.get('Body', {}).get('stkCallback', {})
            checkout_request_id = stk_callback.get('CheckoutRequestID')
            result_code = stk_callback.get('ResultCode')
            result_desc = stk_callback.get('ResultDesc')

            # Find the transaction log using the checkout_request_id
            try:
                transaction = MpesaTransaction.objects.get(checkout_request_id=checkout_request_id)
            except MpesaTransaction.DoesNotExist:
                # Log this error, it means we got a callback for a transaction we don't have
                print(f"ERROR: Callback for unknown CheckoutRequestID: {checkout_request_id}")
                return HttpResponse(status=404)

            # Update the transaction log with the result
            transaction.result_code = result_code
            transaction.result_description = result_desc

            if result_code == 0:
                # Payment was successful!
                # Extract receipt number and date from the callback metadata
                callback_metadata = stk_callback.get('CallbackMetadata', {}).get('Item', [])
                for item in callback_metadata:
                    if item.get('Name') == 'MpesaReceiptNumber':
                        transaction.mpesa_receipt_number = item.get('Value', '')
                    if item.get('Name') == 'TransactionDate':
                        transaction.transaction_date = item.get('Value', '')

                transaction.save()

                # !!! MARK THE ORDER AS PAID !!!
                order = transaction.order
                order.paid = True
                order.mpesa_code = transaction.mpesa_receipt_number
                order.save()

                # --- CLEAR THE USER'S CART USING THE ORDER-CART LINK ---
                if order.cart:
                    cart_obj = order.cart
                    cart_obj.items.all().delete()
                    cart_obj.checked_out = True
                    cart_obj.save()
                    print(f"SUCCESS: Cleared cart {cart_obj.id} for order {order.id}")
                else:
                    print(f"SUCCESS: Order {order.id} paid. Note: No cart was linked to this order.")

                print(f"SUCCESS: Order {order.id} confirmed paid. M-Pesa Receipt: {transaction.mpesa_receipt_number}")

            else:
                # Payment failed
                transaction.save()
                print(f"FAILURE: Order {transaction.order.id} failed. Reason: {result_desc}")

            # Safaricom expects a response to acknowledge receipt
            response_data = {
                "ResultCode": 0,  # Acknowledge we received the callback successfully
                "ResultDesc": "Accepted"
            }
            return HttpResponse(json.dumps(response_data), content_type='application/json')

        except json.JSONDecodeError as e:
            print("ERROR: Failed to decode MPesa callback JSON:", e)
            return HttpResponse(status=400)

    return HttpResponse(status=405)  # Method Not Allowed