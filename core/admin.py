from django.contrib import admin
from django.utils import timezone

from .models import (
    Cart,
    Category,
    CustomerAddress,
    Article,
    ContentPage,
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


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name", "description")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price", "stock_quantity", "is_active", "is_demo")
    list_filter = ("is_active", "is_demo", "category")
    list_editable = ("price", "stock_quantity", "is_active")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name", "sku", "summary", "description")
    readonly_fields = ("created_at", "updated_at")


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product", "product_name", "sku", "unit_price", "quantity")
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "public_id",
        "full_name",
        "email",
        "status",
        "payment_status",
        "subtotal",
        "tracking_carrier",
        "tracking_number",
        "paid_at",
        "is_demo",
        "created_at",
    )
    list_filter = ("status", "payment_status", "is_demo", "paid_at", "created_at")
    search_fields = ("public_id", "full_name", "email")
    readonly_fields = (
        "public_id",
        "user",
        "session_key",
        "full_name",
        "email",
        "phone",
        "address_line_1",
        "address_line_2",
        "city",
        "region",
        "postal_code",
        "country",
        "subtotal",
        "is_demo",
        "paid_at",
        "updated_at",
        "created_at",
    )
    inlines = (OrderItemInline,)

    def save_model(self, request, obj, form, change):
        if obj.payment_status == Order.PaymentStatus.PAID and obj.paid_at is None:
            obj.paid_at = timezone.now()
        super().save_model(request, obj, form, change)


@admin.register(ReturnRequest)
class ReturnRequestAdmin(admin.ModelAdmin):
    list_display = ("order", "status", "reason", "created_at", "updated_at")
    list_filter = ("status", "reason", "created_at")
    search_fields = ("order__public_id", "order__full_name", "order__email", "details")
    readonly_fields = ("order", "reason", "details", "created_at", "updated_at")
    fields = (
        "order",
        "reason",
        "details",
        "status",
        "customer_message",
        "internal_notes",
        "created_at",
        "updated_at",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(CustomerAddress)
class CustomerAddressAdmin(admin.ModelAdmin):
    list_display = ("full_name", "user", "city", "region", "is_default")
    list_filter = ("is_default", "country")
    search_fields = ("full_name", "user__username", "user__email", "postal_code")


class WishlistItemInline(admin.TabularInline):
    model = WishlistItem
    extra = 0


@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ("user", "created_at")
    search_fields = ("user__username", "user__email")
    inlines = (WishlistItemInline,)


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "session_key", "created_at", "updated_at")
    search_fields = ("user__username", "user__email", "session_key")


@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "is_published", "updated_at")
    list_filter = ("is_published",)
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name", "summary", "description")


@admin.register(ResearchReference)
class ResearchReferenceAdmin(admin.ModelAdmin):
    list_display = ("title", "source_name", "is_approved", "created_at")
    list_filter = ("is_approved", "created_at")
    search_fields = ("title", "source_name", "citation", "summary")
    filter_horizontal = ("ingredients", "products")


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ("title", "is_published", "is_demo", "published_at", "updated_at")
    list_filter = ("is_published", "is_demo", "published_at")
    prepopulated_fields = {"slug": ("title",)}
    search_fields = ("title", "excerpt", "body")


@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):
    list_display = ("question", "sort_order", "is_published", "updated_at")
    list_filter = ("is_published",)
    search_fields = ("question", "answer")


@admin.register(ContentPage)
class ContentPageAdmin(admin.ModelAdmin):
    list_display = ("title", "slug", "is_published", "is_placeholder", "updated_at")
    list_filter = ("is_published", "is_placeholder")
    search_fields = ("title", "intro", "body")


@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    list_display = ("name", "enquiry_type", "email", "status", "created_at")
    list_filter = ("enquiry_type", "status", "created_at")
    list_editable = ("status",)
    search_fields = ("name", "email", "organization", "message")
    readonly_fields = ("created_at", "updated_at")
