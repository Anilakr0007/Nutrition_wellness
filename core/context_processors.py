from django.db.models import Sum

from .models import Cart


def cart_summary(request):
    if request.user.is_authenticated:
        carts = Cart.objects.filter(user=request.user)
    elif request.session.session_key:
        carts = Cart.objects.filter(session_key=request.session.session_key)
    else:
        return {"cart_item_count": 0}

    item_count = carts.aggregate(total=Sum("items__quantity"))["total"] or 0
    return {"cart_item_count": item_count}
