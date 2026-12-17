# Nutrition & Wellness

A Django-based starter for a responsive nutrition and wellness storefront.

## Requirements

- Python 3.12 or newer
- PostgreSQL for a shared/production deployment (SQLite is used locally by default)

## Local development

In PowerShell:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py seed_demo_catalog
python manage.py seed_demo_content
python manage.py runserver
```

Open <http://127.0.0.1:8000/>. The health endpoint is <http://127.0.0.1:8000/health/>.
Browse the catalog at <http://127.0.0.1:8000/shop/>. Manage products and categories at <http://127.0.0.1:8000/admin/> after creating a staff user with `python manage.py createsuperuser`.

The sample catalog command creates clearly labelled demo products with illustrative prices and placeholder copy. Replace all demo fields with approved product information before launch. Product and category image uploads are supported; production deployments need persistent media storage.

The sample content command adds a clearly marked About placeholder, draft policy placeholders, one sample educational article, and introductory FAQs. Ingredient profiles and scientific references are intentionally not fabricated; add them through Django admin only after review and approval.

## Shopping flow status

The current development flow supports guest and signed-in carts, optional accounts, saved addresses, a customer wishlist, order history, and a checkout/order record. Guests can view their confirmation only in the browser session that placed the order.

Live payment is intentionally not connected. Demo-catalog checkouts are recorded as demo-only; non-demo checkouts are marked **awaiting payment setup**. No payment is taken, no stock is reserved, and pending orders must not be fulfilled. Shipping and tax calculations are not included yet. Configure a payment provider, delivery rules, inventory reservation, and production order operations before accepting real orders.

## Content and support

The site includes About, science/ingredient, journal, FAQ, contact, and policy-placeholder routes. Staff can manage approved ingredients, references, articles, FAQs, pages, and enquiries in Django admin. Only published articles, ingredients, FAQs, and approved research references appear publicly. Contact submissions are saved for staff review; outbound email notification is not configured.

To use PostgreSQL, set `DATABASE_URL` in `.env` to a PostgreSQL connection URL. Set `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=false`, `DJANGO_ALLOWED_HOSTS`, and `DJANGO_CSRF_TRUSTED_ORIGINS` in the deployment environment before deploying. Never use the example development secret in production.

Production mode requires a long random secret, explicit allowed hosts, and a PostgreSQL `DATABASE_URL`. WhiteNoise serves static files after `python manage.py collectstatic --noinput`. Set `DJANGO_MEDIA_ROOT` to persistent storage when uploaded media is enabled. SMTP configuration uses `DJANGO_EMAIL_*` environment variables; enquiry notifications are not wired up yet.

See [OPERATIONS.md](OPERATIONS.md) for deployment, backup/restore, release-smoke-test, and maintenance procedures. Actual hosting resources, email credentials, persistent media, backup schedules, and domain settings still need environment-specific configuration.

## Order operations

Phase 6 adds staff-managed fulfillment statuses and HTTPS carrier tracking details, plus one return request per delivered, payment-confirmed, non-demo order. Staff enter shipment updates manually in Django admin. Return requests are reviewed there; they do not create labels or issue refunds. Guest access remains tied to the originating browser session.

Staff with order, return-request, and enquiry view permissions can view aggregate sales and operations metrics at `/staff/reports/` or via the **Store reports** link in Django admin. Reports use confirmed payment timestamps and omit customer contact details. Phase 7's real payment, shipping, tax, email, and production-host integrations still require provider and infrastructure decisions.

## Project structure

- `config/` — Django settings and ASGI/WSGI entry points
- `core/` — initial home and health views, routes, and foundation tests
- `templates/` — shared HTML templates
- `static/` — CSS and other frontend assets
- `media/` — uploaded product and category imagery (local development)
- `OPERATIONS.md` — deployment and maintenance runbook

See [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) for the application roadmap.
