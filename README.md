Mini Amazon – Data Dunk
=======================

Team
----
- David Boham  
- Ethan Liao  
- Mati Gandarias  
- Cyril Rikh

Milestone 4 Video: youtube.com/watch?v=_6MOLFfOIv0&feature=youtu.be  
Final Submission Video: TBD  
Grading: Individual Scoring

Overview
--------
This repository contains our end-to-end “Mini Amazon” clone that we have been iterating on throughout the semester. The app is a Flask + PostgreSQL project that supports product browsing, full-text search with filtering, seller tools, wishlists, shopping carts, purchases, reviews, and a responsive Bootstrap-based frontend. This README highlights how to run the project and, most importantly, where every major piece of functionality lives.

Repository Map
--------------
```
amazon.py                   – Entry point that imports app.create_app().
app/
  __init__.py               – Flask factory, blueprint registration, LoginManager.
  config.py                 – Loads environment-based DB + secret settings.
  db.py                     – SQLAlchemy engine helper for parameterized queries.
  index.py                  – Landing page blueprint (recent purchases feed).
  users.py                  – Auth, registration, profile update, seller opt-in.
  product.py                – Product list/search/detail routes incl. filters + AJAX.
  product_feedback.py       – Review CRUD endpoints.
  sellers.py                – Seller inventory + order management flows.
  carts.py                  – Buyer cart + checkout routes.
  wishlist.py               – Wishlist routes for saving/favoriting products.
  models/                   – Thin data-access layer for each domain (Product,
                              Inventory, Order, Purchase, User, Wishlist, etc.).
  templates/                – Jinja templates (base.html, account pages, cart,
                              seller dashboards, product pages, etc.).
  static/css/               – Dedicated CSS per page (product_search.css, etc.).
  static/product-images/    – Demo images referenced by templates.
db/
  create.sql, load.sql      – Schema and bulk data import scripts.
  triggers.sql              – Database-side triggers (inventory, auditing, etc.).
  setup.sh                  – Helper to recreate + seed DB from the command line.
install.sh                  – Convenience script to configure `.flaskenv` + install deps.
poetry.lock / pyproject.toml – Python dependency definitions.
```

Feature Guide – Where Everything Lives
--------------------------------------
| Feature / Requirement | Where to Look |
| --- | --- |
| **Product catalog + search filters** | `app/product.py` (routes `/search`, `/product/<id>`, `/get_highest_cost_k`), templates under `app/templates/product/`, and styling in `app/static/css/product_search.css`. Pagination, category filters, tag parsing, and AJAX inventory/review loaders live here. |
| **Product creation/editing for sellers** | `app/product.py` seller-only routes (`create_product`, `edit_product` templates) plus form markup under `app/templates/product/create_product.html` and `edit_product.html`. |
| **Seller inventory + order management** | `app/sellers.py` blueprint handles inventory CRUD and fulfillment/cancellation logic, backed by `app/models/inventory.py` and `app/models/order.py`. Templates: `app/templates/seller_inventory.html`, `seller_orders.html`. |
| **Shopping cart + checkout** | `app/carts.py` routes, cart persistence in `app/models/carts.py`, UI in `app/templates/my_cart.html`. |
| **Wishlist & recommendations** | `app/wishlist.py` blueprint tied to `app/models/wishlist.py`, rendered through `app/templates/wishlist.html`. |
| **User auth & profile management** | Forms and logic inside `app/users.py`, templates under `app/templates/login.html`, `register.html`, `account*.html`. Uses `flask_login` setup in `app/__init__.py` plus DB helpers in `app/models/user.py`. |
| **Reviews & ratings** | `app/product_feedback.py` handles viewing, creating, and moderating feedback. Templates: `app/templates/product_feedback_form.html`, `all_reviews*.html`, `my_feedback.html`. Model definitions live in `app/models/product_feedback.py`. |
| **Homepage purchase history** | `app/index.py` uses `app/models/purchase.py` + `app/models/product.py` to show authenticated users the latest purchases. Template: `app/templates/index.html`. |
| **Database schema + data** | Everything under `db/`: `create.sql` defines tables, `triggers.sql` enforces invariants (inventory, order fulfillment), and `data/` contains CSVs referenced by `load.sql`. |

Testing & Debugging Tips
------------------------
- `poetry run flask shell` grants access to helper classes (e.g., `Product.search(...)`) for ad-hoc debugging.
- Enable SQL echoing by temporarily tweaking `app/db.py` to add `echo=True` in `create_engine()` if deeper visibility is needed.

Contact
-------
For any questions or grading clarifications, reach out to the team members listed above.
