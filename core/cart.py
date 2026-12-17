from django.db import transaction

from .models import Cart, CartItem, Product

MAX_CART_QUANTITY = 99


class CartError(ValueError):
    pass


def _session_key(request):
    if not request.session.session_key:
        request.session.create()
    return request.session.session_key


def get_cart(request):
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        if request.session.session_key:
            merge_guest_cart(request.user, request.session.session_key, cart=cart)
        return cart

    cart, _ = Cart.objects.get_or_create(session_key=_session_key(request))
    return cart


@transaction.atomic
def merge_guest_cart(user, session_key, cart=None):
    guest_cart = (
        Cart.objects.select_for_update()
        .filter(session_key=session_key)
        .first()
    )
    if guest_cart is None:
        return cart

    if cart is None:
        cart, _ = Cart.objects.get_or_create(user=user)
        cart = Cart.objects.select_for_update().get(pk=cart.pk)

    for guest_item in guest_cart.items.select_related("product"):
        product = guest_item.product
        if not product.is_active or product.stock_quantity < 1:
            continue
        current_item = cart.items.filter(product=product).first()
        current_quantity = current_item.quantity if current_item else 0
        quantity = min(
            MAX_CART_QUANTITY,
            product.stock_quantity,
            current_quantity + guest_item.quantity,
        )
        if current_item:
            current_item.quantity = quantity
            current_item.save(update_fields=["quantity"])
        elif quantity:
            CartItem.objects.create(cart=cart, product=product, quantity=quantity)
    guest_cart.delete()
    return cart


@transaction.atomic
def add_product(cart, product, quantity):
    cart = Cart.objects.select_for_update().get(pk=cart.pk)
    product = Product.objects.select_for_update().get(pk=product.pk)
    if not product.is_active:
        raise CartError("This product is not available.")
    if product.stock_quantity < 1:
        raise CartError("This product is currently out of stock.")

    item = cart.items.select_for_update().filter(product=product).first()
    current_quantity = item.quantity if item else 0
    requested_quantity = current_quantity + quantity
    if requested_quantity > min(MAX_CART_QUANTITY, product.stock_quantity):
        raise CartError(
            f"Only {product.stock_quantity} of this product are currently available."
        )
    if item:
        item.quantity = requested_quantity
        item.save(update_fields=["quantity"])
        return item
    return CartItem.objects.create(cart=cart, product=product, quantity=quantity)


@transaction.atomic
def update_item_quantity(item, quantity):
    Cart.objects.select_for_update().get(pk=item.cart_id)
    item = CartItem.objects.select_for_update().select_related("product").get(pk=item.pk)
    product = Product.objects.select_for_update().get(pk=item.product_id)
    if quantity == 0:
        item.delete()
        return
    if not product.is_active:
        raise CartError("This product is no longer available.")
    if quantity > min(MAX_CART_QUANTITY, product.stock_quantity):
        raise CartError(
            f"Only {product.stock_quantity} of this product are currently available."
        )
    item.quantity = quantity
    item.save(update_fields=["quantity"])
