from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST
from products.models import Product
from .models import CartItem
from .cart import cart

@require_POST
def cart_add(request, product_id):
    # Get the cart from the context processor
    cart_obj = cart(request)['cart']
    product = get_object_or_404(Product, id=product_id)
    # Try to get an existing line item, or create a new one
    cart_item, created = CartItem.objects.get_or_create(
        cart=cart_obj,
        product=product,
    )
    if not created:
        cart_item.quantity += 1
        cart_item.save()
    return redirect('cart:cart_detail')

def cart_detail(request):
    cart_obj = cart(request)['cart']
    return render(request, 'cart/detail.html', {'cart': cart_obj})