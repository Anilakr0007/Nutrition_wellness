from django.test import TestCase
from django.urls import reverse

from .models import Category, Product


class FoundationPageTests(TestCase):
    def test_homepage_renders_shared_branding(self):
        response = self.client.get(reverse("core:home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Thoughtful nutrition")
        self.assertContains(response, 'href="/static/css/site.css"')

    def test_health_endpoint_returns_ok(self):
        response = self.client.get(reverse("core:health"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})


class CatalogPageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.daily_category = Category.objects.create(
            name="Daily Wellness",
            slug="daily-wellness",
        )
        cls.active_product = Product.objects.create(
            category=cls.daily_category,
            name="Demo Botanical Blend",
            slug="demo-botanical-blend",
            sku="DEMO-BOTANICAL",
            summary="Illustrative catalog entry for layout testing.",
            description="Placeholder copy; replace with approved product information.",
            price="499.00",
            stock_quantity=5,
            is_active=True,
            is_demo=True,
        )
        Product.objects.create(
            category=cls.daily_category,
            name="Demo Daily Essentials",
            slug="demo-daily-essentials",
            sku="DEMO-ESSENTIALS",
            summary="Another illustrative catalog entry.",
            description="Placeholder copy.",
            price="799.00",
            stock_quantity=2,
            is_active=True,
            is_demo=True,
        )
        Product.objects.create(
            category=cls.daily_category,
            name="Draft Product",
            slug="draft-product",
            sku="DRAFT-001",
            summary="Not yet published.",
            description="This product must remain hidden.",
            price="100.00",
            is_active=False,
        )

    def test_shop_shows_active_products_and_searches_catalog(self):
        response = self.client.get(reverse("core:shop"), {"q": "botanical"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Demo Botanical Blend")
        self.assertNotContains(response, "Draft Product")
        self.assertEqual(response.context["page_obj"].paginator.count, 1)

    def test_shop_filters_by_category_and_sorts_by_price(self):
        response = self.client.get(
            reverse("core:shop"),
            {"category": "daily-wellness", "sort": "price_desc"},
        )

        self.assertEqual(response.status_code, 200)
        products = list(response.context["page_obj"].object_list)
        self.assertEqual([product.name for product in products], [
            "Demo Daily Essentials",
            "Demo Botanical Blend",
        ])

    def test_invalid_sort_uses_safe_default(self):
        response = self.client.get(reverse("core:shop"), {"sort": "arbitrary-field"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["sort"], "name")

    def test_product_detail_displays_demo_notice(self):
        response = self.client.get(
            reverse("core:product_detail", kwargs={"slug": self.active_product.slug})
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Catalog demo only")
        self.assertContains(response, "499.00")

    def test_shop_paginates_results_and_keeps_sort_filter(self):
        for index in range(10):
            Product.objects.create(
                category=self.daily_category,
                name=f"Demo Listing {index}",
                slug=f"demo-listing-{index}",
                sku=f"DEMO-LISTING-{index}",
                summary="Pagination fixture.",
                description="Placeholder copy.",
                price="250.00",
                is_active=True,
                is_demo=True,
            )

        response = self.client.get(
            reverse("core:shop"),
            {"page": "2", "sort": "price_asc", "category": "daily-wellness"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page_obj"].number, 2)
        self.assertEqual(response.context["page_obj"].paginator.count, 12)
        self.assertContains(
            response,
            "?page=1&amp;sort=price_asc&amp;category=daily-wellness",
        )

    def test_inactive_product_detail_returns_not_found(self):
        response = self.client.get(
            reverse("core:product_detail", kwargs={"slug": "draft-product"})
        )

        self.assertEqual(response.status_code, 404)

    def test_homepage_includes_active_catalog(self):
        response = self.client.get(reverse("core:home"))

        self.assertContains(response, "Demo Botanical Blend")
        self.assertNotContains(response, "Draft Product")
