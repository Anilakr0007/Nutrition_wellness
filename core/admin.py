from django.contrib import admin

from .models import Category, Product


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
