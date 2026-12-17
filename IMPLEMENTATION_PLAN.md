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

## 8. Quality and acceptance criteria

- Home, shop, product, cart, account, and support pages are usable on mobile and desktop.
- Semantic HTML, keyboard-accessible controls, visible focus states, useful labels, and meaningful image alt text are used.
- Server-side validation is applied to all submitted data; authorization checks protect account, order, and admin data.
- Passwords use Django's authentication system; CSRF protection, secure production cookies, HTTPS, and environment-managed secrets are configured.
- Prices are stored/calculated using decimal-safe types and displayed consistently in INR.
- Product availability, order totals, and order item prices are validated on the server, not trusted from browser input.
- Tests cover core models, catalog/search/filter behavior, forms, permissions, cart actions, and the agreed checkout/order flow.
- Health and nutrition information is factual, appropriately qualified, and reviewed against approved labels and evidence; the app does not present itself as a substitute for professional medical advice.

## 9. Open decisions before implementation

1. What are the approved product names, SKUs, descriptions, prices, images, and stock details?
2. Is checkout required for the first release, and which payment and shipping providers should be used?
3. Should users be able to check out as guests, or must they create an account?
4. Which brand assets, fonts, colors, and product imagery may be used?
5. Who will approve research references and health-related product claims?
6. Which domain, hosting plan, database, email provider, and media-storage service are available?

## 10. Suggested first implementation milestone

Start with Phase 1 and a small Phase 2 slice: shared responsive layout, home page, shop listing, and one complete product detail page backed by Django models/admin. This validates the visual direction and data model before investing in checkout or a large content catalog.
