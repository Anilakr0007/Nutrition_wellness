# Operations and Release Runbook

This runbook covers the current Django application. Provider-specific resources,
credentials, backup schedules, and retention periods must be agreed and configured
before production launch.

## Required production configuration

Set these values in the hosting provider's secret/environment settings, not in Git:

- `DJANGO_DEBUG=false`
- `DJANGO_SECRET_KEY`: a randomly generated value of at least 50 characters
- `DJANGO_ALLOWED_HOSTS`: comma-separated exact hostnames for the deployment
- `DATABASE_URL`: managed PostgreSQL URL; production startup rejects SQLite or a missing URL
- `DJANGO_CSRF_TRUSTED_ORIGINS`: full `https://` origins when the deployment needs them
- `DJANGO_MEDIA_ROOT`: persistent mounted directory if product/category uploads are enabled
- `DJANGO_EMAIL_HOST`, `DJANGO_EMAIL_PORT`, `DJANGO_EMAIL_HOST_USER`,
  `DJANGO_EMAIL_HOST_PASSWORD`, `DJANGO_EMAIL_USE_TLS`, and `DJANGO_DEFAULT_FROM_EMAIL`
  when SMTP delivery is configured

The application redirects production HTTP requests to HTTPS, marks session and CSRF
cookies secure, and serves collected static files with WhiteNoise. HSTS is enabled
for one year by default in production. Enable
`DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS` or `DJANGO_SECURE_HSTS_PRELOAD` only after
confirming that every applicable hostname is permanently HTTPS-only.

Email notifications are not yet sent by contact/order workflows. SMTP settings here
provide deployment configuration for future notifications; test delivery before
enabling any sending code.

## Build and release

From the repository root, using the deployment environment:

```powershell
python -m pip install -r requirements.txt
python manage.py check --deploy
python manage.py migrate --noinput
python manage.py collectstatic --noinput
gunicorn config.wsgi:application
```

Configure the host to run the WSGI server as its web process and to provide its
managed PostgreSQL URL and persistent media directory. Do not run `seed_demo_catalog`
or `seed_demo_content` in production. Review migrations before release; take a
database backup before applying schema changes.

After each release, verify `/health/`, `/ready/`, the home page, shop/product detail,
guest cart/checkout behavior, account sign-in, contact form validation, and static
CSS delivery. Confirm that admin access is restricted to authorized staff and that
no demo-only catalog entries are exposed as saleable products.

## Order fulfillment and returns

In Django admin, update a real order's payment status only after payment-provider
confirmation. The database prevents demo orders from leaving demo-only status and
prevents unpaid orders from entering paid/fulfillment statuses. After confirmation,
staff can set processing/shipped/delivered status and HTTPS carrier tracking details.

Paid sales and product reports are available from the **Store reports** link in the
admin header. Staff must have the `view_order`, `view_returnrequest`, and `view_enquiry`
permissions. Reports use payment-confirmation timestamps and exclude demo, unpaid,
cancelled, and refunded orders. The page shows aggregate metrics only, not customer
contact information.

Review customer-submitted requests in **Return requests**. Set the request status
and, when appropriate, add a customer-facing message; keep internal notes out of
that field. Requests are limited to one per delivered, paid, non-demo order. Review
does not authorize an automatic refund or create a label; handle those only under
an approved provider and returns policy.

## PostgreSQL backup and restore

Use the hosting provider's managed backup feature where available, with an explicit
retention schedule and access controls. For a manual PostgreSQL backup, use the
provider-supported PostgreSQL client and store the backup outside the application
container:

```powershell
pg_dump "$env:DATABASE_URL" --format=custom --file="nutrition-wellness.dump"
```

Restore into a separate recovery database first, then verify migrations and key
catalog/order records before any production cutover. Never test a restore by
overwriting the active production database. Back up uploaded media separately;
database snapshots do not include files in `DJANGO_MEDIA_ROOT`.

## Incident and maintenance checklist

- Check application and database logs for failed requests, readiness errors, and
  migration failures; logs should not contain secrets or payment credentials.
- Keep Django and dependencies updated, run the test suite, deployment checks, and
  migration checks before release.
- Confirm backup completion and periodically rehearse a restore into an isolated
  environment.
- Restrict admin accounts, rotate compromised credentials, and review enquiry
  retention/access requirements before collecting real customer data.
- Do not accept real payments or fulfill pending orders until a payment provider,
  shipping/tax rules, inventory reservation, email delivery, legal copy, and approved
  product/research information have been configured and tested.
