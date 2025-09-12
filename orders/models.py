from django.db import models
from django.conf import settings
from products.models import Product
from cart.models import Cart  # <-- ADD THIS IMPORT

class Order(models.Model):
    # Link to a user (can be NULL for guests)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='orders'
    )
    # Link to the cart that was used to create this order
    cart = models.ForeignKey(  # <-- ADD THIS FIELD
        Cart,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='orders'
    )
    # Guest Customer Information (Critical for M-Pesa and delivery)
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    email = models.EmailField()
    phone_number = models.CharField(max_length=15)  # Essential for M-Pesa
    address = models.CharField(max_length=250)
    postal_code = models.CharField(max_length=20, blank=True)
    city = models.CharField(max_length=100)
    # Order Details
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
    paid = models.BooleanField(default=False)  # Set to True when M-Pesa confirms payment
    # M-Pesa Reference (to confirm payment)
    mpesa_code = models.CharField(max_length=100, blank=True)  # Stores the M-Pesa transaction code

    class Meta:
        ordering = ['-created']
        indexes = [
            models.Index(fields=['-created']),
        ]

    def __str__(self):
        return f'Order {self.id}'

    def get_total_cost(self):
        return sum(item.get_cost() for item in self.items.all())


class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, related_name='order_items', on_delete=models.CASCADE)
    price = models.DecimalField(max_digits=10, decimal_places=2)  # Snapshot of price at time of order
    quantity = models.PositiveIntegerField(default=1)

    def __str__(self):
        return str(self.id)

    def get_cost(self):
        return self.price * self.quantity