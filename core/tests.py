from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib import admin
from django.contrib.auth.models import Permission, User
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.utils import OperationalError
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .admin import OrderAdmin
from .models import (
    Cart,
    CartItem,
    Category,
    ContentPage,
    CustomerAddress,
    Article,
    Enquiry,
    FAQ,
    Ingredient,
    Order,
    OrderItem,
    Product,
    ResearchReference,
    ReturnRequest,
    WishlistItem,
)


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

    def test_readiness_endpoint_checks_database(self):
        response = self.client.get(reverse("core:readiness"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"status": "ok", "checks": {"database": "ok"}},
        )

    def test_readiness_endpoint_returns_unavailable_when_database_fails(self):
        with (
            self.assertLogs("core.views", level="ERROR"),
            self.assertLogs("django.request", level="ERROR"),
            patch("core.views.connection.cursor", side_effect=OperationalError),
        ):
            response = self.client.get(reverse("core:readiness"))

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json(),
            {"status": "unavailable", "checks": {"database": "unavailable"}},
        )

    @override_settings(DEBUG=False, ALLOWED_HOSTS=["testserver"])
    def test_custom_not_found_page_is_served_in_production_mode(self):
        response = self.client.get("/this-page-does-not-exist/")

        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "We couldn't find that page.", status_code=404)
        self.assertNotContains(response, "Technical details", status_code=404)

    @override_settings(DEBUG=False, ALLOWED_HOSTS=["testserver"])
    def test_csrf_failure_uses_safe_error_page(self):
        client = Client(enforce_csrf_checks=True)
        response = client.post(reverse("core:contact"), {})

        self.assertEqual(response.status_code, 403)
        self.assertContains(response, "Your request was blocked", status_code=403)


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
        self.assertEqual(
            [product.name for product in products],
            ["Demo Daily Essentials", "Demo Botanical Blend"],
        )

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
                price=Decimal("250.00"),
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


class ShoppingFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(
            name="Everyday Wellbeing",
            slug="everyday-wellbeing",
        )
        cls.demo_product = Product.objects.create(
            category=cls.category,
            name="Demo Checkout Product",
            slug="demo-checkout-product",
            sku="DEMO-CHECKOUT",
            summary="Demo product for cart and checkout tests.",
            description="Placeholder copy.",
            price=Decimal("500.00"),
            stock_quantity=5,
            is_active=True,
            is_demo=True,
        )
        cls.real_product = Product.objects.create(
            category=cls.category,
            name="Catalog Product",
            slug="catalog-product",
            sku="CATALOG-001",
            summary="Non-demo product for pending payment checkout tests.",
            description="Approved-information placeholder.",
            price=Decimal("725.50"),
            stock_quantity=4,
            is_active=True,
        )
        cls.user = User.objects.create_user(
            username="customer",
            email="customer@example.com",
            password="test-password-123",
            first_name="Test",
            last_name="Customer",
        )
        cls.other_user = User.objects.create_user(
            username="another-customer",
            email="other@example.com",
            password="test-password-456",
        )

    def checkout_data(self, **overrides):
        data = {
            "full_name": "Test Customer",
            "email": "customer@example.com",
            "phone": "9999999999",
            "address_line_1": "12 Example Road",
            "address_line_2": "",
            "city": "Pune",
            "region": "Maharashtra",
            "postal_code": "411001",
            "country": "India",
        }
        data.update(overrides)
        return data

    def create_delivered_order(self, **overrides):
        order_data = {
            "user": self.user,
            "full_name": "Test Customer",
            "email": "customer@example.com",
            "address_line_1": "12 Example Road",
            "city": "Pune",
            "region": "Maharashtra",
            "postal_code": "411001",
            "country": "India",
            "status": Order.Status.DELIVERED,
            "payment_status": Order.PaymentStatus.PAID,
            "subtotal": Decimal("500.00"),
            "tracking_carrier": "Example Carrier",
            "tracking_number": "TRACK-123",
            "tracking_url": "https://carrier.example/track/TRACK-123",
        }
        order_data.update(overrides)
        return Order.objects.create(**order_data)

    def test_account_pages_redirect_anonymous_visitors_to_sign_in(self):
        response = self.client.get(reverse("core:address_book"))

        self.assertRedirects(
            response,
            f"{reverse('core:login')}?next={reverse('core:address_book')}",
        )

    def add_product_to_bag(self, product=None, quantity=1):
        product = product or self.demo_product
        return self.client.post(
            reverse("core:add_cart_item", kwargs={"slug": product.slug}),
            {"quantity": quantity},
        )

    def test_guest_cart_updates_and_rejects_quantity_above_stock(self):
        self.add_product_to_bag(quantity=2)
        cart = Cart.objects.get(session_key=self.client.session.session_key)
        item = cart.items.get(product=self.demo_product)
        self.assertEqual(cart.subtotal, 1000)

        self.client.post(
            reverse("core:update_cart_item", kwargs={"item_id": item.pk}),
            {"quantity": 6},
        )
        item.refresh_from_db()
        self.assertEqual(item.quantity, 2)

        self.client.post(
            reverse("core:update_cart_item", kwargs={"item_id": item.pk}),
            {"quantity": 0},
        )
        self.assertFalse(CartItem.objects.filter(pk=item.pk).exists())

    def test_guest_cart_merges_into_account_on_login(self):
        self.add_product_to_bag(quantity=2)
        old_session_key = self.client.session.session_key
        response = self.client.post(
            reverse("core:login"),
            {"username": "customer", "password": "test-password-123"},
        )
        self.assertRedirects(response, reverse("core:account"))

        cart = Cart.objects.get(user=self.user)
        self.assertEqual(cart.items.get(product=self.demo_product).quantity, 2)
        self.assertFalse(Cart.objects.filter(session_key=old_session_key).exists())

    def test_signup_preserves_guest_cart(self):
        self.add_product_to_bag(quantity=1)
        response = self.client.post(
            reverse("core:signup"),
            {
                "username": "new-customer",
                "email": "new@example.com",
                "first_name": "New",
                "last_name": "Customer",
                "password1": "Safe-test-password-2026",
                "password2": "Safe-test-password-2026",
            },
        )

        self.assertRedirects(response, reverse("core:account"))
        user = User.objects.get(username="new-customer")
        cart = Cart.objects.get(user=user)
        self.assertEqual(cart.items.get(product=self.demo_product).quantity, 1)

    def test_demo_checkout_creates_demo_only_order_and_clears_cart(self):
        self.add_product_to_bag(quantity=2)
        cart = Cart.objects.get(session_key=self.client.session.session_key)
        response = self.client.post(
            reverse("core:checkout"),
            self.checkout_data(),
        )

        order = Order.objects.get()
        self.assertRedirects(
            response,
            reverse("core:order_detail", kwargs={"public_id": order.public_id}),
            fetch_redirect_response=False,
        )
        self.assertEqual(order.status, Order.Status.DEMO_ONLY)
        self.assertEqual(order.payment_status, Order.PaymentStatus.NOT_APPLICABLE)
        self.assertEqual(order.subtotal, 1000)
        self.assertEqual(order.items.get().unit_price, self.demo_product.price)
        self.assertFalse(cart.items.exists())
        self.assertEqual(
            self.client.get(
                reverse("core:order_detail", kwargs={"public_id": order.public_id})
            ).status_code,
            200,
        )

    def test_guest_cannot_view_another_sessions_order(self):
        self.add_product_to_bag()
        self.client.post(reverse("core:checkout"), self.checkout_data())
        order = Order.objects.get()

        other_client = self.client_class()
        response = other_client.get(
            reverse("core:order_detail", kwargs={"public_id": order.public_id})
        )

        self.assertEqual(response.status_code, 404)

    def test_customer_cannot_view_another_users_order(self):
        order = Order.objects.create(
            user=self.other_user,
            full_name="Other Customer",
            email="other@example.com",
            address_line_1="1 Private Lane",
            city="Delhi",
            region="Delhi",
            postal_code="110001",
            country="India",
            subtotal=Decimal("100.00"),
        )
        self.client.force_login(self.user)

        response = self.client.get(
            reverse("core:order_detail", kwargs={"public_id": order.public_id})
        )

        self.assertEqual(response.status_code, 404)

    def test_customer_can_view_tracking_and_submit_return_request(self):
        order = self.create_delivered_order()
        self.client.force_login(self.user)

        detail_response = self.client.get(
            reverse("core:order_detail", kwargs={"public_id": order.public_id})
        )
        self.assertContains(detail_response, "Example Carrier")
        self.assertContains(detail_response, "TRACK-123")
        self.assertContains(detail_response, "Request a return")

        return_url = reverse(
            "core:order_return_request",
            kwargs={"public_id": order.public_id},
        )
        form_response = self.client.get(return_url)
        self.assertContains(form_response, "Request a")
        self.assertContains(form_response, "Item arrived damaged")
        response = self.client.post(
            return_url,
            {"reason": ReturnRequest.Reason.DAMAGED, "details": "Outer box was damaged."},
        )

        self.assertRedirects(
            response,
            reverse("core:order_detail", kwargs={"public_id": order.public_id}),
        )
        return_request = ReturnRequest.objects.get(order=order)
        self.assertEqual(return_request.status, ReturnRequest.Status.PENDING)
        return_request.customer_message = "The team is reviewing your request."
        return_request.internal_notes = "Internal follow-up only."
        return_request.save()

        updated_detail = self.client.get(
            reverse("core:order_detail", kwargs={"public_id": order.public_id})
        )
        self.assertContains(updated_detail, "Pending review")
        self.assertContains(updated_detail, "The team is reviewing your request.")
        self.assertNotContains(updated_detail, "Internal follow-up only.")

        duplicate_response = self.client.post(
            return_url,
            {"reason": ReturnRequest.Reason.OTHER, "details": "Second request."},
        )
        self.assertRedirects(
            duplicate_response,
            reverse("core:order_detail", kwargs={"public_id": order.public_id}),
        )
        self.assertEqual(ReturnRequest.objects.filter(order=order).count(), 1)

    def test_return_requests_require_a_paid_delivered_non_demo_order(self):
        unpaid_order = Order.objects.create(
            user=self.user,
            full_name="Test Customer",
            email="customer@example.com",
            address_line_1="12 Example Road",
            city="Pune",
            region="Maharashtra",
            postal_code="411001",
            country="India",
            subtotal=Decimal("100.00"),
        )
        demo_order = self.create_delivered_order(
            is_demo=True,
            status=Order.Status.DEMO_ONLY,
            payment_status=Order.PaymentStatus.NOT_APPLICABLE,
        )
        processing_order = self.create_delivered_order(
            status=Order.Status.PROCESSING,
            payment_status=Order.PaymentStatus.PAID,
        )
        self.client.force_login(self.user)

        for order in (unpaid_order, demo_order, processing_order):
            response = self.client.post(
                reverse("core:order_return_request", kwargs={"public_id": order.public_id}),
                {"reason": ReturnRequest.Reason.OTHER, "details": "Request."},
            )
            self.assertRedirects(
                response,
                reverse("core:order_detail", kwargs={"public_id": order.public_id}),
            )

        self.assertFalse(ReturnRequest.objects.exists())

    def test_tracking_url_must_use_https(self):
        order = self.create_delivered_order()
        order.tracking_url = "http://carrier.example/track/TRACK-123"

        with self.assertRaises(ValidationError):
            order.full_clean()

    def test_customer_cannot_request_return_for_another_users_order(self):
        order = self.create_delivered_order(user=self.other_user)
        self.client.force_login(self.user)

        response = self.client.get(
            reverse("core:order_return_request", kwargs={"public_id": order.public_id})
        )

        self.assertEqual(response.status_code, 404)

    def test_guest_return_request_is_limited_to_the_order_session(self):
        session_key = self.client.session.session_key
        order = self.create_delivered_order(
            user=None,
            session_key=session_key,
        )
        return_url = reverse(
            "core:order_return_request",
            kwargs={"public_id": order.public_id},
        )

        response = self.client.post(
            return_url,
            {"reason": ReturnRequest.Reason.OTHER, "details": "Packaging issue."},
        )

        self.assertRedirects(
            response,
            reverse("core:order_detail", kwargs={"public_id": order.public_id}),
        )
        self.assertTrue(ReturnRequest.objects.filter(order=order).exists())

        other_client = self.client_class()
        self.assertEqual(other_client.get(return_url).status_code, 404)

    def test_unpaid_order_cannot_be_advanced_to_fulfillment(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_delivered_order(
                    status=Order.Status.SHIPPED,
                    payment_status=Order.PaymentStatus.NOT_CONFIGURED,
                )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_delivered_order(
                    is_demo=True,
                    status=Order.Status.SHIPPED,
                    payment_status=Order.PaymentStatus.PAID,
                )

    def test_real_product_checkout_remains_pending_payment(self):
        self.client.force_login(self.user)
        self.add_product_to_bag(self.real_product)
        response = self.client.post(
            reverse("core:checkout"),
            self.checkout_data(save_address="on"),
        )

        order = Order.objects.get()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(order.status, Order.Status.AWAITING_PAYMENT)
        self.assertEqual(order.payment_status, Order.PaymentStatus.NOT_CONFIGURED)
        self.assertFalse(order.is_demo)
        self.assertEqual(order.user, self.user)
        self.assertEqual(order.subtotal, self.real_product.price)
        self.assertTrue(CustomerAddress.objects.filter(user=self.user, is_default=True).exists())

    def test_checkout_rejects_mixing_demo_and_real_products(self):
        self.add_product_to_bag(self.demo_product)
        self.client.post(
            reverse("core:add_cart_item", kwargs={"slug": self.real_product.slug}),
            {"quantity": 1},
        )
        response = self.client.post(
            reverse("core:checkout"),
            self.checkout_data(),
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(Order.objects.exists())

    def test_wishlist_is_private_to_signed_in_customer(self):
        self.client.post(
            reverse("core:toggle_wishlist", kwargs={"slug": self.demo_product.slug})
        )
        self.assertFalse(WishlistItem.objects.exists())

        self.client.force_login(self.user)
        self.client.post(
            reverse("core:toggle_wishlist", kwargs={"slug": self.demo_product.slug})
        )
        self.assertTrue(WishlistItem.objects.filter(wishlist__user=self.user).exists())
        self.assertEqual(
            self.client.get(reverse("core:wishlist")).status_code,
            200,
        )

    def test_customer_cannot_delete_another_users_address(self):
        address = CustomerAddress.objects.create(
            user=self.other_user,
            full_name="Other Customer",
            address_line_1="1 Private Lane",
            city="Delhi",
            region="Delhi",
            postal_code="110001",
            country="India",
        )
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("core:delete_address", kwargs={"address_id": address.pk})
        )

        self.assertEqual(response.status_code, 404)
        self.assertTrue(CustomerAddress.objects.filter(pk=address.pk).exists())


class EditorialAndSupportTests(TestCase):
    def test_science_page_shows_only_published_ingredients_and_approved_sources(self):
        published = Ingredient.objects.create(
            name="Sample Ingredient",
            slug="sample-ingredient",
            summary="Editorial placeholder for testing.",
            is_published=True,
        )
        draft = Ingredient.objects.create(
            name="Unpublished Ingredient",
            slug="unpublished-ingredient",
            summary="Not public.",
        )
        approved = ResearchReference.objects.create(
            title="Approved source",
            source_name="Example Journal",
            source_url="https://example.com/study",
            is_approved=True,
        )
        approved.ingredients.add(published)
        ResearchReference.objects.create(
            title="Unapproved source",
            source_name="Draft",
            is_approved=False,
        )

        response = self.client.get(reverse("core:science"))

        self.assertContains(response, "Sample Ingredient")
        self.assertContains(response, "Approved source")
        self.assertNotContains(response, "Unpublished Ingredient")
        self.assertNotContains(response, "Unapproved source")
        self.assertContains(response, 'rel="noopener noreferrer"')
        self.assertEqual(
            self.client.get(
                reverse("core:ingredient_detail", kwargs={"slug": draft.slug})
            ).status_code,
            404,
        )

    def test_blog_lists_only_published_articles(self):
        published = Article.objects.create(
            title="Published sample",
            slug="published-sample",
            excerpt="General editorial content.",
            body="Original sample text.",
            is_published=True,
            is_demo=True,
            published_at=timezone.now(),
        )
        draft = Article.objects.create(
            title="Draft sample",
            slug="draft-sample",
            excerpt="Not public.",
            body="Draft.",
        )

        response = self.client.get(reverse("core:blog"))

        self.assertContains(response, "Published sample")
        self.assertNotContains(response, "Draft sample")
        self.assertEqual(
            self.client.get(
                reverse("core:article_detail", kwargs={"slug": published.slug})
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(
                reverse("core:article_detail", kwargs={"slug": draft.slug})
            ).status_code,
            404,
        )

    def test_faq_and_placeholder_policy_page_render(self):
        FAQ.objects.create(
            question="Published question?",
            answer="Published answer.",
            is_published=True,
        )
        FAQ.objects.create(
            question="Draft question?",
            answer="Draft answer.",
        )
        ContentPage.objects.create(
            slug="privacy",
            title="Privacy information",
            body="Placeholder privacy text.",
            is_published=True,
            is_placeholder=True,
        )

        faq_response = self.client.get(reverse("core:faq"))
        privacy_response = self.client.get(
            reverse("core:content_page", kwargs={"slug": "privacy"})
        )

        self.assertContains(faq_response, "Published question?")
        self.assertNotContains(faq_response, "Draft question?")
        self.assertContains(privacy_response, "Draft placeholder")
        self.assertContains(privacy_response, "not a final legal")

    def test_contact_form_stores_valid_enquiry_and_rejects_invalid_email(self):
        form_data = {
            "enquiry_type": Enquiry.EnquiryType.COLLABORATION,
            "name": "Sample Contact",
            "email": "not-an-email",
            "organization": "Example Studio",
            "phone": "",
            "message": "A test enquiry.",
        }
        invalid_response = self.client.post(reverse("core:contact"), form_data)
        self.assertEqual(invalid_response.status_code, 200)
        self.assertFalse(Enquiry.objects.exists())

        form_data["email"] = "contact@example.com"
        valid_response = self.client.post(reverse("core:contact"), form_data)

        self.assertRedirects(valid_response, reverse("core:contact"))
        enquiry = Enquiry.objects.get()
        self.assertEqual(enquiry.enquiry_type, Enquiry.EnquiryType.COLLABORATION)
        self.assertEqual(enquiry.status, Enquiry.Status.NEW)

    def test_contact_form_prefills_supported_enquiry_type(self):
        response = self.client.get(
            reverse("core:contact"),
            {"type": Enquiry.EnquiryType.DISTRIBUTION},
        )

        self.assertEqual(
            response.context["form"]["enquiry_type"].value(),
            Enquiry.EnquiryType.DISTRIBUTION,
        )


class StaffReportingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff_user = User.objects.create_user(
            username="store-staff",
            password="staff-password-123",
            is_staff=True,
        )
        cls.limited_staff_user = User.objects.create_user(
            username="limited-store-staff",
            password="limited-staff-password-123",
            is_staff=True,
        )
        required_permissions = Permission.objects.filter(
            content_type__app_label="core",
            codename__in=(
                "view_order",
                "view_returnrequest",
                "view_enquiry",
            ),
        )
        cls.staff_user.user_permissions.add(*required_permissions)
        cls.customer = User.objects.create_user(
            username="report-customer",
            email="private-customer@example.com",
            password="customer-password-123",
        )

    def create_order(self, **overrides):
        order_data = {
            "user": self.customer,
            "full_name": "Private Customer",
            "email": "private-customer@example.com",
            "address_line_1": "Private Street",
            "city": "Pune",
            "region": "Maharashtra",
            "postal_code": "411001",
            "country": "India",
            "status": Order.Status.DELIVERED,
            "payment_status": Order.PaymentStatus.PAID,
            "subtotal": Decimal("100.00"),
            "paid_at": timezone.now(),
        }
        order_data.update(overrides)
        return Order.objects.create(**order_data)

    def test_staff_report_is_not_available_to_customers(self):
        anonymous_response = self.client.get(reverse("core:staff_reports"))
        self.assertEqual(anonymous_response.status_code, 302)

        self.client.force_login(self.customer)
        customer_response = self.client.get(reverse("core:staff_reports"))
        self.assertEqual(customer_response.status_code, 302)

        self.client.force_login(self.limited_staff_user)
        with self.assertLogs("django.request", level="WARNING"):
            limited_staff_response = self.client.get(reverse("core:staff_reports"))
        self.assertEqual(limited_staff_response.status_code, 403)
        admin_response = self.client.get(reverse("admin:index"))
        self.assertNotContains(admin_response, "Store reports")

    def test_staff_report_aggregates_only_recent_confirmed_non_demo_sales(self):
        now = timezone.now()
        paid_order = self.create_order(subtotal=Decimal("250.00"))
        processing_order = self.create_order(
            status=Order.Status.PROCESSING,
            subtotal=Decimal("50.00"),
        )
        old_order = self.create_order(
            subtotal=Decimal("999.00"),
            paid_at=now - timedelta(days=45),
        )
        OrderItem.objects.create(
            order=paid_order,
            product_name="Everyday Nutrient",
            sku="SKU-REPORT-1",
            unit_price=Decimal("125.00"),
            quantity=2,
        )
        OrderItem.objects.create(
            order=processing_order,
            product_name="Herbal Blend",
            sku="SKU-REPORT-2",
            unit_price=Decimal("50.00"),
            quantity=1,
        )
        OrderItem.objects.create(
            order=old_order,
            product_name="Historical Item",
            sku="SKU-OLD",
            unit_price=Decimal("999.00"),
            quantity=1,
        )
        refunded_order = self.create_order(
            status=Order.Status.CANCELLED,
            payment_status=Order.PaymentStatus.REFUNDED,
            subtotal=Decimal("500.00"),
        )
        cancelled_order = self.create_order(
            status=Order.Status.CANCELLED,
            subtotal=Decimal("500.00"),
        )
        for order, product_name in (
            (refunded_order, "Refunded Item"),
            (cancelled_order, "Cancelled Item"),
        ):
            OrderItem.objects.create(
                order=order,
                product_name=product_name,
                sku=f"SKU-{product_name.split()[0].upper()}",
                unit_price=Decimal("500.00"),
                quantity=1,
            )
        Order.objects.create(
            user=self.customer,
            full_name="Private Customer",
            email="private-customer@example.com",
            address_line_1="Private Street",
            city="Pune",
            region="Maharashtra",
            postal_code="411001",
            country="India",
            status=Order.Status.AWAITING_PAYMENT,
            payment_status=Order.PaymentStatus.NOT_CONFIGURED,
            subtotal=Decimal("750.00"),
        )
        Order.objects.create(
            user=None,
            full_name="Demo Customer",
            email="demo@example.com",
            address_line_1="Demo Street",
            city="Pune",
            region="Maharashtra",
            postal_code="411001",
            country="India",
            status=Order.Status.DEMO_ONLY,
            payment_status=Order.PaymentStatus.NOT_APPLICABLE,
            subtotal=Decimal("900.00"),
            is_demo=True,
        )
        ReturnRequest.objects.create(
            order=paid_order,
            reason=ReturnRequest.Reason.OTHER,
        )
        ReturnRequest.objects.create(
            order=processing_order,
            reason=ReturnRequest.Reason.OTHER,
            status=ReturnRequest.Status.APPROVED,
        )
        Enquiry.objects.create(
            enquiry_type=Enquiry.EnquiryType.GENERAL,
            name="Private Enquirer",
            email="private-enquirer@example.com",
            message="Private enquiry details.",
        )
        self.client.force_login(self.staff_user)

        admin_response = self.client.get(reverse("admin:index"))
        self.assertContains(admin_response, "Store reports")
        response = self.client.get(reverse("core:staff_reports"), {"days": "7"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["metrics"]["paid_order_count"], 2)
        self.assertEqual(
            response.context["metrics"]["sales_total"],
            Decimal("300.00"),
        )
        self.assertEqual(response.context["metrics"]["pending_return_count"], 1)
        self.assertEqual(response.context["metrics"]["new_enquiry_count"], 1)
        self.assertContains(response, "Everyday Nutrient")
        self.assertContains(response, "Herbal Blend")
        self.assertNotContains(response, "Historical Item")
        self.assertNotContains(response, "Refunded Item")
        self.assertNotContains(response, "Cancelled Item")
        self.assertNotContains(response, "Private Customer")
        self.assertNotContains(response, "private-customer@example.com")
        self.assertNotContains(response, "Private enquiry details.")

    def test_admin_records_payment_confirmation_time(self):
        order = self.create_order(
            status=Order.Status.AWAITING_PAYMENT,
            payment_status=Order.PaymentStatus.NOT_CONFIGURED,
            paid_at=None,
        )
        order.status = Order.Status.PAID
        order.payment_status = Order.PaymentStatus.PAID

        OrderAdmin(Order, admin.site).save_model(None, order, None, True)
        order.refresh_from_db()

        self.assertIsNotNone(order.paid_at)

    def test_staff_report_restricts_period_to_supported_options(self):
        self.client.force_login(self.staff_user)

        response = self.client.get(reverse("core:staff_reports"), {"days": "999"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["period"], 30)
