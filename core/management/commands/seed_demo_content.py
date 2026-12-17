from django.core.management.base import BaseCommand
from django.utils import timezone

from core.models import Article, ContentPage, FAQ


CONTENT_PAGES = [
    {
        "slug": "about",
        "title": "About this project",
        "intro": "A demonstration storefront for thoughtful nutrition and everyday wellbeing.",
        "body": (
            "Nutrition & Wellness is a development-stage storefront. The layout and "
            "content demonstrate how brand, product, research, and support information "
            "can be presented.\n\n"
            "Product names, descriptions, prices, imagery, and other catalog details "
            "currently shown are examples. They are not offers for sale and must be "
            "replaced with approved brand and product information before launch."
        ),
        "is_placeholder": True,
    },
    {
        "slug": "privacy",
        "title": "Privacy information",
        "intro": "A final privacy notice has not yet been provided.",
        "body": (
            "This is a placeholder, not a privacy policy. Do not collect customer "
            "information for a public launch until the data controller, purposes, "
            "retention, processors, user rights, and contact details have been reviewed "
            "and published in an approved privacy notice."
        ),
        "is_placeholder": True,
    },
    {
        "slug": "terms",
        "title": "Terms of use",
        "intro": "Final terms have not yet been provided.",
        "body": (
            "This is placeholder text, not a binding set of terms. Approved terms "
            "covering the operator, eligibility, orders, pricing, cancellations, "
            "liability, and dispute handling must be supplied before launch."
        ),
        "is_placeholder": True,
    },
    {
        "slug": "shipping",
        "title": "Shipping information",
        "intro": "Shipping options and timeframes are not configured.",
        "body": (
            "This is a placeholder. No delivery promise, shipping fee, service area, "
            "or dispatch timeframe is currently defined."
        ),
        "is_placeholder": True,
    },
    {
        "slug": "returns",
        "title": "Returns information",
        "intro": "A final returns policy has not yet been provided.",
        "body": (
            "This is a placeholder, not a returns policy. The return window, eligible "
            "items, process, refund timelines, and customer-support contact must be "
            "approved before accepting real orders."
        ),
        "is_placeholder": True,
    },
    {
        "slug": "payments",
        "title": "Payment information",
        "intro": "No payment provider is currently configured.",
        "body": (
            "This development storefront does not process payments. Payment methods, "
            "security information, and provider details will be published after a "
            "payment integration is selected and configured."
        ),
        "is_placeholder": True,
    },
]

DEMO_ARTICLE = {
    "slug": "reading-product-information",
    "title": "A thoughtful way to read product information",
    "excerpt": "A general guide to finding the details you need when reviewing a product label.",
    "body": (
        "Product information can help you understand what a product contains and how "
        "the manufacturer describes its intended use. Look for the full ingredient "
        "list, directions, warnings, and contact details on the approved label.\n\n"
        "Research about an individual ingredient is not, by itself, proof that a "
        "finished product has the same effect. Study results depend on the exact "
        "ingredient, amount, formulation, population, and study design.\n\n"
        "If you have questions about a product and your personal health, speak with "
        "a qualified healthcare professional. This sample article is general "
        "information, not medical advice."
    ),
}

DEMO_FAQS = [
    (
        "Can I buy the demo products?",
        "No. Sample catalog items are for layout and checkout testing only. They are not for sale, and a demo checkout is not a purchase.",
    ),
    (
        "Does checkout take payment?",
        "No. A payment provider is not configured. Real catalog order requests remain pending payment setup and must not be fulfilled.",
    ),
    (
        "Are the ingredient and research details final?",
        "No. Only information reviewed and approved by the site owner should be published. Ingredient research does not guarantee a finished-product outcome.",
    ),
    (
        "Where can I ask a question?",
        "Use the contact form to submit a general, professional, collaboration, distribution, or business enquiry. Submissions are stored for review; email notifications are not configured.",
    ),
]


class Command(BaseCommand):
    help = "Create or refresh original placeholder editorial and support content."

    def handle(self, *args, **options):
        for page_data in CONTENT_PAGES:
            page_data = dict(page_data)
            slug = page_data.pop("slug")
            ContentPage.objects.update_or_create(
                slug=slug,
                defaults={
                    **page_data,
                    "is_published": True,
                },
            )

        Article.objects.update_or_create(
            slug=DEMO_ARTICLE["slug"],
            defaults={
                **DEMO_ARTICLE,
                "is_published": True,
                "is_demo": True,
                "published_at": timezone.now(),
            },
        )

        for sort_order, (question, answer) in enumerate(DEMO_FAQS, start=1):
            FAQ.objects.update_or_create(
                question=question,
                defaults={
                    "answer": answer,
                    "sort_order": sort_order,
                    "is_published": True,
                },
            )

        self.stdout.write(
            self.style.SUCCESS(
                "Created or refreshed placeholder pages, one sample article, and FAQs."
            )
        )
