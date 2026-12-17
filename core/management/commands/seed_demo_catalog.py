from decimal import Decimal

from django.core.management.base import BaseCommand

from core.models import Category, Product


DEMO_PRODUCTS = [
    {
        "category": "Everyday Wellbeing",
        "category_slug": "everyday-wellbeing",
        "name": "Demo Botanical Blend",
        "slug": "demo-botanical-blend",
        "sku": "DEMO-BOTANICAL-001",
        "summary": "A sample product card for testing the storefront layout.",
        "price": Decimal("499.00"),
    },
    {
        "category": "Everyday Wellbeing",
        "category_slug": "everyday-wellbeing",
        "name": "Demo Daily Essentials",
        "slug": "demo-daily-essentials",
        "sku": "DEMO-ESSENTIALS-001",
        "summary": "An illustrative listing with placeholder product information.",
        "price": Decimal("799.00"),
    },
    {
        "category": "Active Living",
        "category_slug": "active-living",
        "name": "Demo Active Living",
        "slug": "demo-active-living",
        "sku": "DEMO-ACTIVE-001",
        "summary": "A sample catalog entry; no health claims are made.",
        "price": Decimal("649.00"),
    },
    {
        "category": "Everyday Wellbeing",
        "category_slug": "everyday-wellbeing",
        "name": "Demo Plant-Based Blend",
        "slug": "demo-plant-based-blend",
        "sku": "DEMO-PLANT-001",
        "summary": "Placeholder content for the product detail and shop views.",
        "price": Decimal("899.00"),
    },
]


class Command(BaseCommand):
    help = "Create or refresh clearly labelled sample products for local development."

    def handle(self, *args, **options):
        for item in DEMO_PRODUCTS:
            category, _ = Category.objects.update_or_create(
                slug=item["category_slug"],
                defaults={
                    "name": item["category"],
                    "description": "Demo category. Replace with approved category copy.",
                },
            )
            Product.objects.update_or_create(
                slug=item["slug"],
                defaults={
                    "category": category,
                    "name": item["name"],
                    "sku": item["sku"],
                    "summary": item["summary"],
                    "description": (
                        "This is illustrative catalog content for development only. "
                        "Replace the description, ingredients, directions, safety "
                        "information, image, price, and availability with approved "
                        "product information before launch. This sample is not an "
                        "offer for sale and makes no health or treatment claims."
                    ),
                    "ingredients": "Placeholder — confirm against the approved product label.",
                    "usage_and_safety": (
                        "Placeholder — add approved directions and safety information "
                        "before publishing a real product."
                    ),
                    "price": item["price"],
                    "stock_quantity": 12,
                    "is_active": True,
                    "is_demo": True,
                },
            )
        self.stdout.write(
            self.style.SUCCESS(
                f"Created or refreshed {len(DEMO_PRODUCTS)} demo products."
            )
        )
