from .models import Cart

def cart(request):
    # Try to get the cart ID from the session
    cart_id = request.session.get('cart_id')
    # Try to get the cart from the database, or create a new one if it doesn't exist
    try:
        cart = Cart.objects.get(id=cart_id, checked_out=False)
    except Cart.DoesNotExist:
        cart = Cart.objects.create()
        request.session['cart_id'] = cart.id
    return {'cart': cart}