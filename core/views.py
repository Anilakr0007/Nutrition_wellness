import logging
from datetime import timedelta
from decimal import Decimal

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.views import LoginView, LogoutView
from django.core.paginator import Paginator
from django.db import DatabaseError, connection, transaction
from django.db.models import Count, DecimalField, F, Q, Sum
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .cart import CartError, add_product, get_cart, merge_guest_cart, update_item_quantity
from .forms import (
    AddToCartForm,
    AddressForm,
    CartQuantityForm,
    CheckoutForm,
    EnquiryForm,
    ReturnRequestForm,
    SignUpForm,
)
from .models import (
    Article,
    Cart,
    CartItem,
    Category,
    ContentPage,
    CustomerAddress,
    Enquiry,
    FAQ,
    Ingredient,
    Order,
    OrderItem,
    Product,
    ResearchReference,
    ReturnRequest,
    Wishlist,
    WishlistItem,
)

logger = logging.getLogger(__name__)


def home(request):
    products = Product.objects.filter(is_active=True).select_related("category")[:4]
    categories = Category.objects.filter(
        products__is_active=True,
    ).distinct()
    featured_articles = Article.objects.filter(
        is_published=True,
        published_at__lte=timezone.now(),
    )[:3]
    return render(
        request,
        "home.html",
        {
            "featured_products": products,
            "categories": categories,
            "featured_articles": featured_articles,
        },
    )


def shop(request):
    products = Product.objects.filter(is_active=True).select_related("category")
    categories = Category.objects.filter(products__is_active=True).distinct()

    query = request.GET.get("q", "").strip()
    if query:
        products = products.filter(
            Q(name__icontains=query)
            | Q(summary__icontains=query)
            | Q(description__icontains=query)
            | Q(category__name__icontains=query)
        )

    category_slug = request.GET.get("category", "").strip()
    if category_slug:
        products = products.filter(category__slug=category_slug)

    sort = request.GET.get("sort", "name")
    sort_options = {
        "name": "name",
        "price_asc": "price",
        "price_desc": "-price",
        "newest": "-created_at",
    }
    if sort not in sort_options:
        sort = "name"
    products = products.order_by(sort_options[sort], "name")

    page_obj = Paginator(products, 9).get_page(request.GET.get("page"))
    return render(
        request,
        "shop.html",
        {
            "page_obj": page_obj,
            "categories": categories,
            "selected_category": category_slug,
            "query": query,
            "sort": sort,
        },
    )


def product_detail(request, slug):
    product = get_object_or_404(
        Product.objects.select_related("category"),
        slug=slug,
        is_active=True,
    )
    related_products = (
        Product.objects.filter(category=product.category, is_active=True)
        .exclude(pk=product.pk)
        .select_related("category")[:3]
    )
    is_wishlisted = False
    if request.user.is_authenticated:
        is_wishlisted = WishlistItem.objects.filter(
            wishlist__user=request.user,
            product=product,
        ).exists()
    return render(
        request,
        "product_detail.html",
        {
            "product": product,
            "related_products": related_products,
            "is_wishlisted": is_wishlisted,
            "add_to_cart_form": AddToCartForm(),
        },
    )


class CustomerLoginView(LoginView):
    template_name = "accounts/login.html"
    next_page = "core:account"

    def form_valid(self, form):
        guest_session_key = self.request.session.session_key
        response = super().form_valid(form)
        if guest_session_key:
            merge_guest_cart(self.request.user, guest_session_key)
        return response


class CustomerLogoutView(LogoutView):
    next_page = "core:home"


def signup(request):
    if request.user.is_authenticated:
        return redirect("core:account")

    form = SignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        guest_session_key = request.session.session_key
        user = form.save()
        login(request, user)
        if guest_session_key:
            merge_guest_cart(user, guest_session_key)
        messages.success(request, "Your account is ready.")
        return redirect("core:account")
    return render(request, "accounts/signup.html", {"form": form})


@login_required
def account(request):
    orders = request.user.orders.all()[:5]
    addresses = request.user.addresses.all()
    return render(
        request,
        "accounts/dashboard.html",
        {"orders": orders, "addresses": addresses},
    )


@login_required
def address_book(request):
    form = AddressForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            address = form.save(commit=False)
            address.user = request.user
            if address.is_default or not request.user.addresses.exists():
                request.user.addresses.update(is_default=False)
                address.is_default = True
            address.save()
        messages.success(request, "Address saved.")
        return redirect("core:address_book")
    return render(
        request,
        "accounts/addresses.html",
        {"form": form, "addresses": request.user.addresses.all()},
    )


@login_required
def delete_address(request, address_id):
    if request.method != "POST":
        return redirect("core:address_book")
    address = get_object_or_404(CustomerAddress, pk=address_id, user=request.user)
    was_default = address.is_default
    address.delete()
    if was_default:
        next_address = request.user.addresses.first()
        if next_address:
            next_address.is_default = True
            next_address.save(update_fields=["is_default"])
    messages.success(request, "Address removed.")
    return redirect("core:address_book")


@login_required
def set_default_address(request, address_id):
    if request.method != "POST":
        return redirect("core:address_book")
    address = get_object_or_404(CustomerAddress, pk=address_id, user=request.user)
    with transaction.atomic():
        request.user.addresses.update(is_default=False)
        address.is_default = True
        address.save(update_fields=["is_default"])
    messages.success(request, "Default address updated.")
    return redirect("core:address_book")


@login_required
def wishlist(request):
    items = WishlistItem.objects.filter(
        wishlist__user=request.user,
        product__is_active=True,
    ).select_related("product", "product__category")
    return render(request, "accounts/wishlist.html", {"items": items})


def toggle_wishlist(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    if request.method != "POST":
        return redirect(product.get_absolute_url())
    if not request.user.is_authenticated:
        messages.info(request, "Sign in to save products to your wishlist.")
        return redirect(f"{reverse('core:login')}?next={product.get_absolute_url()}")

    saved_list, _ = Wishlist.objects.get_or_create(user=request.user)
    item = WishlistItem.objects.filter(wishlist=saved_list, product=product).first()
    if item:
        item.delete()
        messages.success(request, "Product removed from your wishlist.")
    else:
        WishlistItem.objects.create(wishlist=saved_list, product=product)
        messages.success(request, "Product saved to your wishlist.")
    return redirect(product.get_absolute_url())


def cart(request):
    current_cart = get_cart(request)
    items = current_cart.items.select_related("product", "product__category")
    return render(
        request,
        "cart.html",
        {"cart": current_cart, "items": items},
    )


def add_cart_item(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    if request.method != "POST":
        return redirect(product.get_absolute_url())

    form = AddToCartForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Choose a quantity between 1 and 99.")
        return redirect(product.get_absolute_url())
    try:
        add_product(get_cart(request), product, form.cleaned_data["quantity"])
    except CartError as error:
        messages.error(request, str(error))
        return redirect(product.get_absolute_url())
    messages.success(request, "Product added to your bag.")
    return redirect("core:cart")


def update_cart_item_view(request, item_id):
    if request.method != "POST":
        return redirect("core:cart")
    current_cart = get_cart(request)
    item = get_object_or_404(CartItem, pk=item_id, cart=current_cart)
    form = CartQuantityForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Choose a quantity between 0 and 99.")
        return redirect("core:cart")
    try:
        update_item_quantity(item, form.cleaned_data["quantity"])
    except CartError as error:
        messages.error(request, str(error))
        return redirect("core:cart")
    messages.success(request, "Bag updated.")
    return redirect("core:cart")


def remove_cart_item(request, item_id):
    if request.method != "POST":
        return redirect("core:cart")
    current_cart = get_cart(request)
    item = get_object_or_404(CartItem, pk=item_id, cart=current_cart)
    item.delete()
    messages.success(request, "Product removed from your bag.")
    return redirect("core:cart")


def _checkout_initial(request):
    initial = {
        "full_name": request.user.get_full_name() if request.user.is_authenticated else "",
        "email": request.user.email if request.user.is_authenticated else "",
    }
    if request.user.is_authenticated:
        address = request.user.addresses.filter(is_default=True).first()
        if address:
            for field in (
                "full_name",
                "phone",
                "address_line_1",
                "address_line_2",
                "city",
                "region",
                "postal_code",
                "country",
            ):
                initial[field] = getattr(address, field)
    return initial


def _checkout_cart_error(items):
    if not items:
        return "Your bag is empty."
    for item in items:
        if not item.product.is_active:
            return f"{item.product.name} is no longer available."
        if item.quantity > item.product.stock_quantity:
            return f"There is not enough stock for {item.product.name}."
    has_demo = any(item.product.is_demo for item in items)
    if has_demo and not all(item.product.is_demo for item in items):
        return "Demo catalog items must be checked out separately from real products."
    return ""


@transaction.atomic
def checkout(request):
    current_cart = get_cart(request)
    if request.method == "POST":
        form = CheckoutForm(request.POST)
    else:
        form = CheckoutForm(initial=_checkout_initial(request))

    items = list(
        current_cart.items.select_related("product", "product__category")
    )
    if not items:
        messages.info(request, "Add a product to your bag before checking out.")
        return redirect("core:cart")

    if request.method == "POST" and form.is_valid():
        current_cart = Cart.objects.select_for_update().get(pk=current_cart.pk)
        items = list(
            current_cart.items.select_for_update()
            .select_related("product")
            .order_by("pk")
        )
        cart_error = _checkout_cart_error(items)
        if cart_error:
            form.add_error(None, cart_error)
        else:
            is_demo = all(item.product.is_demo for item in items)
            user = request.user if request.user.is_authenticated else None
            session_key = None
            if user is None:
                if not request.session.session_key:
                    request.session.create()
                session_key = request.session.session_key

            order_subtotal = sum(
                (item.product.price * item.quantity for item in items),
                start=Decimal("0.00"),
            )
            order = Order.objects.create(
                user=user,
                session_key=session_key,
                full_name=form.cleaned_data["full_name"],
                email=form.cleaned_data["email"],
                phone=form.cleaned_data["phone"],
                address_line_1=form.cleaned_data["address_line_1"],
                address_line_2=form.cleaned_data["address_line_2"],
                city=form.cleaned_data["city"],
                region=form.cleaned_data["region"],
                postal_code=form.cleaned_data["postal_code"],
                country=form.cleaned_data["country"],
                status=Order.Status.DEMO_ONLY if is_demo else Order.Status.AWAITING_PAYMENT,
                payment_status=(
                    Order.PaymentStatus.NOT_APPLICABLE
                    if is_demo
                    else Order.PaymentStatus.NOT_CONFIGURED
                ),
                subtotal=order_subtotal,
                is_demo=is_demo,
            )
            OrderItem.objects.bulk_create(
                [
                    OrderItem(
                        order=order,
                        product=item.product,
                        product_name=item.product.name,
                        sku=item.product.sku,
                        unit_price=item.product.price,
                        quantity=item.quantity,
                    )
                    for item in items
                ]
            )
            if user and form.cleaned_data["save_address"]:
                user.addresses.update(is_default=False)
                CustomerAddress.objects.create(
                    user=user,
                    full_name=form.cleaned_data["full_name"],
                    phone=form.cleaned_data["phone"],
                    address_line_1=form.cleaned_data["address_line_1"],
                    address_line_2=form.cleaned_data["address_line_2"],
                    city=form.cleaned_data["city"],
                    region=form.cleaned_data["region"],
                    postal_code=form.cleaned_data["postal_code"],
                    country=form.cleaned_data["country"],
                    is_default=True,
                )
            current_cart.items.all().delete()
            messages.success(
                request,
                "Demo order recorded." if is_demo else "Order request recorded.",
            )
            return redirect("core:order_detail", public_id=order.public_id)

    return render(
        request,
        "checkout.html",
        {
            "form": form,
            "items": items,
            "subtotal": current_cart.subtotal,
            "is_demo": bool(items) and all(item.product.is_demo for item in items),
        },
        status=400 if request.method == "POST" and form.errors else 200,
    )


def _accessible_order(request, public_id):
    session_key = request.session.session_key
    if request.user.is_authenticated:
        order_scope = Q(user=request.user)
        if session_key:
            order_scope |= Q(user__isnull=True, session_key=session_key)
    elif session_key:
        order_scope = Q(user__isnull=True, session_key=session_key)
    else:
        raise Http404
    return get_object_or_404(
        Order.objects.prefetch_related("items"),
        order_scope,
        public_id=public_id,
    )


def order_detail(request, public_id):
    order = _accessible_order(request, public_id)
    return_request = ReturnRequest.objects.filter(order=order).first()
    return render(
        request,
        "orders/detail.html",
        {"order": order, "return_request": return_request},
    )


@login_required
def order_history(request):
    orders = request.user.orders.all()
    return render(request, "orders/history.html", {"orders": orders})


@require_http_methods(["GET", "POST"])
def order_return_request(request, public_id):
    order = _accessible_order(request, public_id)
    if not order.can_request_return:
        messages.info(
            request,
            "Return requests are available for delivered, paid orders only.",
        )
        return redirect("core:order_detail", public_id=order.public_id)
    if ReturnRequest.objects.filter(order=order).exists():
        messages.info(request, "A return request already exists for this order.")
        return redirect("core:order_detail", public_id=order.public_id)

    form = ReturnRequestForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            order = Order.objects.select_for_update().get(pk=order.pk)
            if not order.can_request_return:
                form.add_error(
                    None,
                    "This order is no longer eligible for a return request.",
                )
            elif ReturnRequest.objects.filter(order=order).exists():
                form.add_error(
                    None,
                    "A return request already exists for this order.",
                )
            else:
                return_request = form.save(commit=False)
                return_request.order = order
                return_request.save()

        if not form.errors:
            messages.success(
                request,
                "Your return request was sent for staff review. This does not issue a refund.",
            )
            return redirect("core:order_detail", public_id=order.public_id)

    return render(
        request,
        "orders/return_request.html",
        {"order": order, "form": form},
    )


@staff_member_required
@permission_required(
    ("core.view_order", "core.view_returnrequest", "core.view_enquiry"),
    raise_exception=True,
)
def staff_reports(request):
    period_choices = {
        7: "Last 7 days",
        30: "Last 30 days",
        90: "Last 90 days",
    }
    try:
        period = int(request.GET.get("days", "30"))
    except ValueError:
        period = 30
    if period not in period_choices:
        period = 30

    now = timezone.now()
    start = now - timedelta(days=period)
    paid_orders = Order.objects.filter(
        is_demo=False,
        payment_status=Order.PaymentStatus.PAID,
        status__in=[
            Order.Status.PAID,
            Order.Status.PROCESSING,
            Order.Status.SHIPPED,
            Order.Status.DELIVERED,
        ],
        paid_at__gte=start,
        paid_at__lte=now,
    )
    paid_metrics = paid_orders.aggregate(
        order_count=Count("pk"),
        sales_total=Sum("subtotal"),
    )
    top_products = (
        OrderItem.objects.filter(order__in=paid_orders)
        .values("product_name", "sku")
        .annotate(
            units_sold=Sum("quantity"),
            sales_total=Sum(
                F("unit_price") * F("quantity"),
                output_field=DecimalField(max_digits=12, decimal_places=2),
            ),
        )
        .order_by("-sales_total", "product_name")[:10]
    )
    metrics = {
        "paid_order_count": paid_metrics["order_count"],
        "sales_total": paid_metrics["sales_total"] or Decimal("0.00"),
        "pending_return_count": ReturnRequest.objects.filter(
            status=ReturnRequest.Status.PENDING,
        ).count(),
        "new_enquiry_count": Enquiry.objects.filter(
            created_at__gte=start,
            created_at__lte=now,
        ).count(),
    }
    return render(
        request,
        "reports/staff_dashboard.html",
        {
            "metrics": metrics,
            "period": period,
            "period_choices": period_choices,
            "period_label": period_choices[period],
            "top_products": top_products,
        },
    )


def about(request):
    page = get_object_or_404(ContentPage, slug="about", is_published=True)
    return render(request, "content/page.html", {"page": page})


def science(request):
    ingredients = Ingredient.objects.filter(is_published=True)
    references = ResearchReference.objects.filter(is_approved=True).prefetch_related(
        "ingredients",
        "products",
    )
    return render(
        request,
        "content/science.html",
        {"ingredients": ingredients, "references": references},
    )


def ingredient_detail(request, slug):
    ingredient = get_object_or_404(Ingredient, slug=slug, is_published=True)
    references = ingredient.research_references.filter(is_approved=True)
    return render(
        request,
        "content/ingredient_detail.html",
        {"ingredient": ingredient, "references": references},
    )


def blog(request):
    articles = Article.objects.filter(
        is_published=True,
        published_at__lte=timezone.now(),
    )
    return render(request, "content/blog.html", {"articles": articles})


def article_detail(request, slug):
    article = get_object_or_404(
        Article,
        slug=slug,
        is_published=True,
        published_at__lte=timezone.now(),
    )
    return render(request, "content/article_detail.html", {"article": article})


def faq(request):
    questions = FAQ.objects.filter(is_published=True)
    return render(request, "content/faq.html", {"questions": questions})


def content_page(request, slug):
    page = get_object_or_404(ContentPage, slug=slug, is_published=True)
    return render(request, "content/page.html", {"page": page})


def contact(request):
    initial_type = request.GET.get("type", Enquiry.EnquiryType.GENERAL)
    valid_types = Enquiry.EnquiryType.values
    if initial_type not in valid_types:
        initial_type = Enquiry.EnquiryType.GENERAL
    form = EnquiryForm(
        request.POST if request.method == "POST" else None,
        initial={"enquiry_type": initial_type},
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(
            request,
            "Your enquiry has been saved for review. No email notification is configured yet.",
        )
        return redirect("core:contact")
    return render(request, "content/contact.html", {"form": form})


def health(request):
    return JsonResponse({"status": "ok"})


def readiness(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        logger.exception("Readiness database check failed.")
        return JsonResponse(
            {"status": "unavailable", "checks": {"database": "unavailable"}},
            status=503,
        )
    return JsonResponse({"status": "ok", "checks": {"database": "ok"}})


def _error_response(template_name, status):
    return HttpResponse(render_to_string(template_name), status=status)


def bad_request(request, exception=None):
    return _error_response("errors/400.html", 400)


def permission_denied(request, exception=None):
    return _error_response("errors/403.html", 403)


def csrf_failure(request, reason=""):
    return _error_response("errors/403.html", 403)


def page_not_found(request, exception=None):
    return _error_response("errors/404.html", 404)


def server_error(request):
    return _error_response("errors/500.html", 500)
