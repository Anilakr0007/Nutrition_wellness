# Nutrition & Wellness Web Application — Implementation Plan

## 1. Goal

Build an original, responsive nutraceutical storefront inspired by the page structure and shopping experience at <https://nutrition-1100.onrender.com/>. The reference home page presents Global Nutriprime as a research-led wellness brand, with product discovery, ingredient/research content, and customer-support routes.

Recreate the relevant functionality and broad visual character using original branding, copy, and licensed or self-created assets. Do not copy the reference site's proprietary text, images, or source code. Product descriptions and health claims must be reviewed and supported by approved product information.

## 2. Current repository

- The repository currently contains only `README.md`; there is no application code, dependency manifest, test suite, or deployment configuration.
- Establish the project structure and development workflow before implementing product features.

## 3. Reference features observed

- **Storefront home:** branded header, product search, account/wishlist/bag links, hero/carousel, wellness-category navigation, product collections, product cards, and calls to action.
- **Product and science content:** product-specific pages, ingredient information, research links/table, quality and responsible-wellness content, and articles.
- **Customer journeys:** shop and category browsing, account, orders, saved addresses, wishlist, cart, order tracking, returns, FAQ, and contact/enquiry forms.
- **Business enquiries:** professional, collaboration, distribution, and general enquiry entry points.
- **Shared presentation:** long-form landing page, reusable navigation/footer, product imagery, responsive content sections, and clear paths from research to products.

The route list above is based on the rendered home page's visible links. Each destination should be checked directly during implementation; the reference has not been exhaustively audited page by page.

## 4. Recommended technology stack

| Area | Technology | Purpose |
|---|---|---|
| Backend | Python 3.12+ and Django 5.x | Server-rendered application, routing, validation, authentication, admin, and business logic |
| Frontend | Django templates with semantic HTML5, CSS, and lightweight vanilla JavaScript | Responsive pages and accessible interactive elements without a separate frontend build system |
| Data | PostgreSQL in deployed environments; SQLite for an initial local setup if useful | Products, categories, customers, carts, orders, content, and enquiries |
| Static/media files | Django static files plus object storage or deployment-supported media storage | CSS/JS and product/editorial images |
| Testing | Django test framework; browser-level checks for critical journeys where practical | Model, view, form, and shopping-flow validation |
| Hosting | A Python-capable host such as Render, with environment-based configuration | Application hosting, managed database, and deployment |

**XML is not required** for the storefront pages. HTML is the standard markup language for browser interfaces. XML should only be introduced if a concrete integration needs an XML feed or document format.

Use Django's built-in authentication and admin rather than implementing passwords or a content-management interface from scratch. Keep payment processing behind a provider integration; never store raw card data.

## 5. Proposed application scope

### Public pages

- Home (`/`): hero, featured categories, product collections, science/quality sections, research highlights, and editorial links.
- Shop (`/shop`) and category/concern filters.
- Product detail (`/shop/<slug>`): images, price, description, ingredients, usage and safety information, research references, availability, quantity, and add-to-cart action.
- About, ingredient/research content, and blog/article pages.
- Contact and business enquiry forms.
- FAQ, shipping, returns, privacy, terms, and payment-information pages.

### Shopping and customer pages

- Search and product filtering/sorting.
- Cart with quantity changes, removal, subtotal, and checkout handoff.
- Wishlist for signed-in customers; decide whether anonymous wishlist persistence is required before implementation.
- Account registration/login, order history, saved addresses, and order detail.
- Order tracking and return-request entry points.

### Admin and operations

- Django admin workflows for products, categories, stock/availability, editorial content, FAQs, and enquiries.
- Clear validation and useful error states for forms and shopping actions.
- Email notifications for customer enquiries and key order events, subject to configured email credentials.

## 6. Initial data model

- `Category`: name, slug, description, image, and optional wellness concern.
- `Product`: name, slug, SKU, description, price in INR, stock/availability, active flag, and category relation.
- `ProductImage`: product, image, alt text, and display order.
- `Ingredient` and product-ingredient relation: ingredient details and approved references.
- `ResearchReference`: title, source, URL/identifier, summary, and related ingredient/product.
- `Cart` and `CartItem`: customer or session association, product, quantity, and price snapshot as needed.
- `Wishlist` and `WishlistItem`: customer and saved products.
- `Order` and `OrderItem`: customer, totals, status, address snapshot, and item/price snapshots.
- `Address`: customer-owned delivery/contact details.
- `Enquiry`: enquiry type, contact fields, message, status, and timestamps.
- `Article` and `FAQ`: publishable editorial and support content.

Finalize constraints, deletion behavior, tax/shipping calculation, and stock reservation rules before checkout implementation.

## 7. Phased delivery plan

### Phase 1 — Foundation

- Confirm product catalog, brand assets, approved product copy, hosting target, and whether checkout/payment is in the first release.
- Create the Django project, environment configuration, PostgreSQL setup, static/media handling, base templates, navigation, and shared design tokens.
- Add local setup instructions and a minimal health check.

**Exit criteria:** application starts locally, database migrations run, static assets load, and the shared layout works at mobile and desktop widths.

### Phase 2 — Storefront and catalog

- Implement the home page sections and responsive reusable components.
- Add category/shop listing, search, filters, sorting, pagination, product cards, and product detail pages.
- Populate a small approved catalog through Django admin or fixtures.

**Exit criteria:** visitors can navigate from home to a category and product, search/filter products, and view accurate product information.

**Implementation note:** a first catalog slice is now implemented with Django category/product models, admin management, image uploads, shop search/category filters/sorting/pagination, product details, and an idempotent demo-catalog command. Seeded entries are explicitly labeled as placeholders and are not approved product content; replace their descriptions, ingredients, safety information, images, prices, and availability before launch.

### Phase 3 — Customer shopping

- Implement session/customer cart and wishlist, account authentication, addresses, and order history.
- Add checkout preparation and integrate the selected payment/shipping providers only after credentials, test environments, and requirements are confirmed.
- Add order confirmation, status updates, and customer-facing failure/retry states.

**Exit criteria:** a customer can add/update/remove items, complete the agreed checkout flow, and review the resulting order. Payment and order operations are tested with provider test credentials before production.

**Implementation note:** the current build supports guest carts and guest checkout, optional customer accounts, guest-cart merging at login/sign-up, account addresses, a signed-in wishlist, account order history, and session/user-restricted order confirmations. Gateway integration was explicitly deferred; demo orders are marked non-saleable, while non-demo orders remain pending payment setup. No stock reservation, shipping calculation, or tax calculation is active.

### Phase 4 — Research, content, and support

- Implement about/science/ingredient/research pages, blog articles, FAQs, policies, contact, and business enquiry forms.
- Add admin publishing workflows and appropriate source/claim review for nutritional content.

**Exit criteria:** content is manageable by authorized staff, forms validate and report success/failure, and research references are traceable.

**Implementation note:** About, science, ingredient, journal, FAQ, contact, and policy-page routes are implemented with admin-managed content and publication/approval gates. Enquiries are stored in the admin for staff review. The optional `seed_demo_content` command adds clearly labelled placeholders and generic sample editorial only; it creates no ingredient claims or research citations. Legal pages remain placeholders, and outbound email is not configured.

### Phase 5 — Quality, launch, and maintenance

- Test accessibility, responsive layouts, security settings, validation, error pages, and critical user journeys.
- Configure production database, secrets, email, media storage, HTTPS, logging, backups, and deployment.
- Run a production smoke test and document support, backup, and release procedures.

**Exit criteria:** release checklist passes, no secrets are committed, backups and migrations are understood, and critical routes work in the deployed environment.

**Implementation note:** Phase 5 has started with production configuration guards (secret key, hosts, and PostgreSQL), secure-cookie/HTTPS settings, WhiteNoise static serving, configurable SMTP and persistent media paths, console logging, database readiness checks, accessible production error pages, reduced-motion/focus-visible styling, a GitHub Actions quality workflow, and an operations runbook. Django deployment checks and tests cover these controls. A production deployment, real SMTP delivery, persistent media service, managed backup schedule/restore rehearsal, and production smoke test remain blocked on hosting/provider credentials and infrastructure choices.

### Phase 6 — Order operations and customer self-service

- Add staff-managed fulfillment statuses and carrier tracking details to orders.
- Let customers review the current order status and shipment tracking while preserving existing account/session order access restrictions.
- Allow one return request for delivered, payment-confirmed, non-demo orders; staff review and respond through Django admin.
- Keep payment capture, refunds, return labels, and carrier integrations disabled until providers and policies are selected.

**Exit criteria:** customers see only their own order/return information, tracking links are validated and secure, fulfillment cannot advance before payment confirmation, and staff can review requests without implying an automatic refund.

**Implementation note:** Phase 6 now includes staff-managed fulfillment statuses and HTTPS tracking details, private account/session-scoped order details, and one staff-reviewed return request per delivered, payment-confirmed, non-demo order. Database constraints block fulfillment of unpaid orders and prevent demo orders from becoming saleable. Shipment details are entered manually; provider integrations, refund handling, and return labels remain deferred.

### Phase 7 — Production commerce integrations and launch

- Select and integrate a payment provider using its sandbox, idempotent callbacks, and verified webhook signatures; never store card data.
- Configure shipping/tax rules, inventory reservation, and customer/order email delivery with explicit failure handling.
- Deploy with the selected host, domain, PostgreSQL service, persistent media, backups, and monitoring.
- Complete production smoke tests and confirm approved product, research, privacy, and returns content.

**Exit criteria:** provider sandbox flows pass, duplicate/invalid payment events cannot alter orders, stock and order totals are reconciled, production backups are restorable, and all launch settings are verified.

**Implementation note:** provider-specific Phase 7 work is not enabled. The owner confirmed that live payments are not wanted for now and that the catalog must remain demo-only until approved product data is supplied. Shipping/tax calculations and fulfillment remain disabled. The production host/domain, email/media/backup services, and production configuration are still unselected; the app must not be treated as able to accept or fulfill real orders.

### Phase 8 — Analytics and growth

- Provide authorized staff with aggregate sales, paid-order, product, enquiry, and return-request reporting.
- Exclude demo, unpaid, cancelled, and refunded transactions from confirmed sales; do not expose customer contact details in reports.
- Keep date ranges bounded and add marketing/discount features only after business rules and consent requirements are approved.

**Exit criteria:** reports are staff-only, period filters are validated, sales are based on recorded payment confirmation, demo and non-paid orders are excluded, and no customer PII is exposed.

**Implementation note:** the internal staff reports page is implemented with 7/30/90-day filters, paid sales and top-product aggregates, pending return counts, and enquiry counts. It contains no customer identifiers; payment timestamps are recorded when staff confirm a payment. Third-party analytics and marketing features remain deferred.

## 8. Quality and acceptance criteria

### Local implementation audit

- **Responsive layout:** smoke-checked the home, shop, product, cart, contact, FAQ, and science pages at a 360 CSS-pixel mobile viewport with no horizontal overflow. Home, shop, product, contact, login, and signup were also checked at desktop width with no horizontal overflow. This is a targeted browser check, not exhaustive cross-device or cross-browser certification.
- **Accessible structure:** sampled pages expose one primary heading, the tested images have `alt` attributes, and tested form controls have labels. The keyboard skip link reaches the main content, and visible focus styling is present. A full assistive-technology and accessibility audit remains outstanding.
- **Validation and access control:** Django forms validate submitted data on the server; order, account, return, and staff-report access is covered by the application tests and ownership/permission checks.
- **Authentication and deployment security:** Django authentication/password handling and CSRF protection are enabled. Production settings require an explicit secret, allowed hosts, PostgreSQL, HTTPS redirects, and secure cookies. Production configuration still needs real environment values and a deployed smoke test.
- **Prices and order totals:** prices use `DecimalField`/`Decimal` and are displayed in INR. Checkout derives totals and order-item prices from database products rather than browser-submitted prices, and checks product availability server-side.
- **Automated tests:** the Django suite covers catalog, forms, cart/checkout, customer order access, returns, and staff reporting. Latest full local run: 39 tests passed.
- **Health-content review:** public ingredient/reference content is publication-gated and includes non-medical-advice context. Demo content is labelled and makes no product health claims. Approved labels, product copy, citations, policy text, and qualified review are not supplied, so factual/product-claim approval is a launch blocker.

### Release acceptance still outstanding

- Select and configure payment, shipping/tax, email, hosting, persistent media, monitoring, and backup providers.
- Perform production smoke tests and a backup-restore rehearsal against the selected services.
- Replace every demo/placeholder product, policy, and brand asset with approved/licensed launch material.
- Complete a full browser/device and accessibility review, including authenticated customer pages, using the final approved content and deployment.

The local application is a working development build, not a production-ready live store; Phase 7 launch criteria are not met until the above items are resolved.

## 9. Open decisions and launch blockers

| Decision | Current state | Needed before launch |
|---|---|---|
| Approved catalog | Owner confirmed the app must stay demo-only until approved product data is supplied. Existing demo products contain placeholder names/copy/prices and are visibly marked as demo. | Provide approved product names, SKUs, labels, descriptions, ingredients, safety/usage text, prices, stock, and licensed product images before enabling real products. |
| Checkout and payment | Owner confirmed no live payments for now. Guest checkout and optional accounts exist; no payment is captured and real orders remain awaiting payment setup. | Keep payment capture disabled. If live checkout is later requested, select a provider and provide sandbox access through secure configuration. |
| Shipping and tax | Owner left the rules undecided; no rate/tax calculation, carrier integration, or inventory reservation is active. | Keep calculations and fulfillment disabled until delivery regions, rates, tax rules, stock policy, and shipping provider are approved. |
| Customer account policy | Guest checkout is supported; accounts are optional. Wishlist persistence is account-only. | Confirm these behaviors are acceptable for launch or specify changes. |
| Brand assets | The app uses original text branding and CSS artwork; no production logo, fonts, or product imagery were supplied. | Provide owned/licensed brand assets, approved fonts/colors, and product/editorial images. |
| Health/research review | Ingredient claims and references are not seeded; publishing is controlled through staff content workflows. | Assign a qualified reviewer and provide approved label/evidence sources before publishing claims. |
| Legal and support content | Privacy, terms, shipping, returns, and payment pages are placeholders; outbound email is not configured. | Supply approved policies and customer-support contact details; select and configure an email provider. |
| Hosting and operations | Owner selected “Other host/domain” rather than Render, but has not named the host or domain. Local development uses SQLite; production settings require PostgreSQL. | Specify the production host/domain, database, persistent media service, monitoring, backup schedule, and restore owner. Add credentials only through the host's secret manager/environment settings; do not send secrets in chat or commit them. |

These are real business, compliance, and infrastructure inputs. They must not be inferred from the reference site or replaced with fabricated product, legal, or provider details.

## 10. First implementation milestone

**Status: completed locally.** The first milestone's shared responsive layout, home page, shop listing, and model-backed product detail page are implemented. Django admin supports catalog management, local setup/migrations and health endpoints are documented, and the development browser smoke checks and automated suite pass.

The milestone is complete for development validation only. Replace demo content and resolve Section 9 decisions before treating the catalog or checkout as production-ready. Phases 1–8 have implementation work in this repository; provider-dependent Phase 7 launch work remains blocked as described above.
