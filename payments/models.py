from django.db import models
from orders.models import Order

class MpesaTransaction(models.Model):
    """
    Model to log all M-Pesa transaction attempts and their responses.
    This is crucial for debugging and record-keeping.
    """
    order = models.ForeignKey(Order, related_name='mpesa_transactions', on_delete=models.CASCADE)
    phone_number = models.CharField(max_length=15)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    # Safaricom API References
    checkout_request_id = models.CharField(max_length=100, blank=True)
    merchant_request_id = models.CharField(max_length=100, blank=True)
    # Final Confirmation Details
    result_code = models.IntegerField(null=True, blank=True)
    result_description = models.TextField(blank=True)
    mpesa_receipt_number = models.CharField(max_length=100, blank=True) # The important payment reference
    transaction_date = models.DateTimeField(null=True, blank=True)
    # Timestamps
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created']

    def __str__(self):
        return f"TX {self.id} - Order {self.order.id} - {self.amount}"