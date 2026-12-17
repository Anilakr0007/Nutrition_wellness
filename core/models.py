import uuid
from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator, URLValidator
from django.conf import settings
from django.db import models
from django.db.models import Q
from django.urls import reverse


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=110, unique=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="categories/", blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Product(models.Model):
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
    )
    name = models.CharField(max_length=160)
    slug = models.SlugField(max_length=180, unique=True)
    sku = models.CharField(max_length=64, unique=True)
    summary = models.CharField(max_length=240)
    description = models.TextField()
    ingredients = models.TextField(blank=True)
    usage_and_safety = models.TextField(blank=True)
    image = models.ImageField(upload_to="products/", blank=True)
    price = models.DecimalField(
        max_digits=9,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    stock_quantity = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=False)
    is_demo = models.BooleanField(
        default=False,
        help_text="Show a clear demo label and placeholder notice on the storefront.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("core:product_detail", kwargs={"slug": self.slug})

    @property
    def is_available(self):
        return self.stock_quantity > 0


class Cart(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="carts",
        null=True,
        blank=True,
    )
    session_key = models.CharField(max_length=40, unique=True, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(user__isnull=False, session_key__isnull=True)
                    | Q(user__isnull=True, session_key__isnull=False)
                ),
                name="cart_has_one_owner",
            )
        ]

    def __str__(self):
        return f"Cart {self.pk}"

    @property
    def subtotal(self):
        return sum(
            (item.product.price * item.quantity for item in self.items.select_related("product")),
            start=Decimal("0.00"),
        )

    @property
    def item_count(self):
        return sum(item.quantity for item in self.items.all())


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="cart_items",
    )
    quantity = models.PositiveSmallIntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(99)],
    )
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("cart", "product"),
                name="one_cart_line_per_product",
            ),
            models.CheckConstraint(
                condition=Q(quantity__gte=1) & Q(quantity__lte=99),
                name="cart_quantity_between_1_and_99",
            ),
        ]

    def __str__(self):
        return f"{self.quantity} × {self.product.name}"

    @property
    def line_total(self):
        return self.product.price * self.quantity


class Wishlist(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="wishlist",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Wishlist for {self.user}"


class WishlistItem(models.Model):
    wishlist = models.ForeignKey(
        Wishlist,
        on_delete=models.CASCADE,
        related_name="items",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="wishlist_items",
    )
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-added_at"]
        constraints = [
            models.UniqueConstraint(
                fields=("wishlist", "product"),
                name="one_wishlist_entry_per_product",
            )
        ]

    def __str__(self):
        return f"{self.product.name} in {self.wishlist}"


class CustomerAddress(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="addresses",
    )
    full_name = models.CharField(max_length=160)
    phone = models.CharField(max_length=32, blank=True)
    address_line_1 = models.CharField(max_length=200)
    address_line_2 = models.CharField(max_length=200, blank=True)
    city = models.CharField(max_length=100)
    region = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=24)
    country = models.CharField(max_length=80, default="India")
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_default", "-created_at"]

    def __str__(self):
        return f"{self.full_name} — {self.city}"


class Order(models.Model):
    class Status(models.TextChoices):
        AWAITING_PAYMENT = "awaiting_payment", "Awaiting payment setup"
        DEMO_ONLY = "demo_only", "Demo only — not for sale"
        PAID = "paid", "Paid"
        PROCESSING = "processing", "Processing"
        SHIPPED = "shipped", "Shipped"
        DELIVERED = "delivered", "Delivered"
        CANCELLED = "cancelled", "Cancelled"

    class PaymentStatus(models.TextChoices):
        NOT_CONFIGURED = "not_configured", "Payment not configured"
        NOT_APPLICABLE = "not_applicable", "Not applicable (demo)"
        PAID = "paid", "Paid"
        FAILED = "failed", "Failed"
        REFUNDED = "refunded", "Refunded"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="orders",
        null=True,
        blank=True,
    )
    session_key = models.CharField(max_length=40, null=True, blank=True)
    full_name = models.CharField(max_length=160)
    email = models.EmailField()
    phone = models.CharField(max_length=32, blank=True)
    address_line_1 = models.CharField(max_length=200)
    address_line_2 = models.CharField(max_length=200, blank=True)
    city = models.CharField(max_length=100)
    region = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=24)
    country = models.CharField(max_length=80)
    status = models.CharField(
        max_length=24,
        choices=Status.choices,
        default=Status.AWAITING_PAYMENT,
        help_text="Do not advance beyond payment until a provider confirms payment.",
    )
    payment_status = models.CharField(
        max_length=24,
        choices=PaymentStatus.choices,
        default=PaymentStatus.NOT_CONFIGURED,
        help_text="Only mark paid after confirmation from the payment provider.",
    )
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    is_demo = models.BooleanField(default=False)
    paid_at = models.DateTimeField(null=True, blank=True, editable=False)
    tracking_carrier = models.CharField(max_length=100, blank=True)
    tracking_number = models.CharField(max_length=120, blank=True)
    tracking_url = models.URLField(blank=True, validators=[URLValidator(schemes=["https"])])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    ~Q(is_demo=True)
                    | Q(
                        status="demo_only",
                        payment_status="not_applicable",
                    )
                ),
                name="demo_order_non_saleable",
            ),
            models.CheckConstraint(
                condition=(
                    ~Q(status="demo_only")
                    | Q(is_demo=True, payment_status="not_applicable")
                ),
                name="demo_status_requires_demo",
            ),
            models.CheckConstraint(
                condition=(
                    ~Q(status__in=["paid", "processing", "shipped", "delivered"])
                    | Q(payment_status="paid")
                ),
                name="fulfillment_requires_payment",
            ),
        ]

    def __str__(self):
        return f"Order {self.public_id}"

    @property
    def can_request_return(self):
        return (
            not self.is_demo
            and self.status == self.Status.DELIVERED
            and self.payment_status == self.PaymentStatus.PAID
        )


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        related_name="order_items",
        null=True,
        blank=True,
    )
    product_name = models.CharField(max_length=160)
    sku = models.CharField(max_length=64)
    unit_price = models.DecimalField(max_digits=9, decimal_places=2)
    quantity = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ["id"]

    @property
    def line_total(self):
        return self.unit_price * self.quantity

    def __str__(self):
        return f"{self.quantity} × {self.product_name}"


class ReturnRequest(models.Model):
    class Reason(models.TextChoices):
        DAMAGED = "damaged", "Item arrived damaged"
        INCORRECT_ITEM = "incorrect_item", "Received the wrong item"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending review"
        APPROVED = "approved", "Approved"
        DECLINED = "declined", "Declined"
        COMPLETED = "completed", "Completed"

    order = models.OneToOneField(
        Order,
        on_delete=models.PROTECT,
        related_name="return_request",
    )
    reason = models.CharField(max_length=24, choices=Reason.choices)
    details = models.TextField(max_length=2000, blank=True)
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.PENDING,
    )
    customer_message = models.TextField(max_length=2000, blank=True)
    internal_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Return request for order {self.order.public_id}"


class Ingredient(models.Model):
    name = models.CharField(max_length=140, unique=True)
    slug = models.SlugField(max_length=160, unique=True)
    summary = models.CharField(max_length=240)
    description = models.TextField(blank=True)
    is_published = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("core:ingredient_detail", kwargs={"slug": self.slug})


class ResearchReference(models.Model):
    title = models.CharField(max_length=240)
    source_name = models.CharField(max_length=200)
    source_url = models.URLField(blank=True)
    citation = models.TextField(blank=True)
    summary = models.TextField(blank=True)
    ingredients = models.ManyToManyField(
        Ingredient,
        related_name="research_references",
        blank=True,
    )
    products = models.ManyToManyField(
        Product,
        related_name="research_references",
        blank=True,
    )
    is_approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["source_name", "title"]

    def __str__(self):
        return self.title


class Article(models.Model):
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True)
    excerpt = models.CharField(max_length=300)
    body = models.TextField()
    is_published = models.BooleanField(default=False)
    is_demo = models.BooleanField(default=False)
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-published_at", "title"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("core:article_detail", kwargs={"slug": self.slug})


class FAQ(models.Model):
    question = models.CharField(max_length=240)
    answer = models.TextField()
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_published = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["sort_order", "question"]
        verbose_name = "FAQ"
        verbose_name_plural = "FAQs"

    def __str__(self):
        return self.question


class ContentPage(models.Model):
    slug = models.SlugField(max_length=100, unique=True)
    title = models.CharField(max_length=200)
    intro = models.CharField(max_length=300, blank=True)
    body = models.TextField(blank=True)
    is_published = models.BooleanField(default=False)
    is_placeholder = models.BooleanField(
        default=False,
        help_text="Display a warning that this content is a draft placeholder.",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return self.title


class Enquiry(models.Model):
    class EnquiryType(models.TextChoices):
        GENERAL = "general", "General"
        PROFESSIONAL = "professional", "Healthcare professional"
        COLLABORATION = "collaboration", "Collaboration"
        DISTRIBUTION = "distribution", "Distribution"
        BUSINESS = "business", "Business"

    class Status(models.TextChoices):
        NEW = "new", "New"
        IN_REVIEW = "in_review", "In review"
        RESPONDED = "responded", "Responded"
        CLOSED = "closed", "Closed"

    enquiry_type = models.CharField(
        max_length=24,
        choices=EnquiryType.choices,
        default=EnquiryType.GENERAL,
    )
    name = models.CharField(max_length=160)
    email = models.EmailField()
    organization = models.CharField(max_length=160, blank=True)
    phone = models.CharField(max_length=32, blank=True)
    message = models.TextField(max_length=5000)
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.NEW,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.get_enquiry_type_display()}: {self.name}"
