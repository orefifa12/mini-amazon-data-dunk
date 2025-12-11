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

Feature Guide – Where Everything Lives
--------------------------------------

Users Guru - Matias Gandarias
--------------------------------------
`app/users.py` - This blueprint owns all user-facing routes: authentication, registration, account management, balance actions, and purchase history.
login(): Renders the login page (GET) and authenticates users (POST).
register(): Displays registration form (GET) and creates a new user (POST).
logout(): Logs the current user out and redirects home.
account(): Renders the user account overview page.
update_info(): GET pre-fills user info; POST updates email, name, address, and optionally password.
account_balance(): Handles deposits and withdrawals via two independent forms; updates balance accordingly.
purchase_history(): Retrieves the user's order items (via Orders + OrderItems) and renders purchase history.
purchases(uid): JSON API that returns structured purchase data for the authenticated user.
become_seller(): Marks the current user as a seller and refreshes their session state.

`app/models/user.py` - Core User model backing authentication, profile data, balances, and basic user search.
__init__(): Stores id, email, name, address, balance, and seller flag on the User object.
get_by_auth(): Authenticates a user by email + password hash and returns a User instance on success.
email_exists(): Checks if an email is already registered in the Users table.
register(): Inserts a new user with hashed password and returns the created User.
get(): Loads a User by id; also wired as the Flask-Login user_loader.
email_already_taken(): Checks if an email is used by someone other than the given user id (for profile updates).
update_profile(): Updates email, name, address, and optionally password; returns the updated User.
update_balance(): Atomically adjusts a user’s balance by a given amount and returns the updated User.
search_by_name(): Finds users by partial, case-insensitive match on first name, last name, or full name.

`app/templates/account.html` - Main “My Account” hub page. Renders the account header and tab-style navigation for Balance, Update Profile Info, My Reviews, and Purchase History, and greets the logged-in user.

`app/templates/account_balance.html` - “My Account – Balance” tab. Shows current balance, displays flash messages, and renders two separate forms for depositing and withdrawing funds (amount + bank/routing info) using depositform and withdrawform from users.account_balance.

`app/templates/account_update_info.html` - “My Account – Update Profile Info” tab. Renders a form (from AccountForm) for editing first name, last name, email, and address, optionally changing the password, shows any flash messages, and provides a button to return to the home page.

`app/templates/purchase_history.html` - “My Account – Purchase History” tab. Shows a table of the user’s past order items (order ID, product name, quantity, time purchased, status, delivery date), with each Purchase ID linking into the detailed buyer orders view (carts.buyer_orders).

Products Guru - John Park
--------------------------------------
`app/product.py` - This is the blueprint that owns all product routes. all product components that call to the backend utilize these routes. 

* `_seller_required()`: An internal helper method that checks if the user is both logged in and a seller.
* `get_highest_cost_k()`: Finds the k most expensive products in the db (deprecated)
* `search()`: Returns the results of searches based on the category, sorting, filters, and seach value.
* `product_page()`: Brings user the product page of a specified product.
* `create_product()`: when the method is `GET`, it renders the create product page. If the method is `POST`, it takes all inputted data on the create product page and *creates* a new product with the data.
* `edit_product()`: Like create_product(), two methods can be used. The `GET` fetches the page and renders it. The `POST` taks all inputted data and *updates*
* `search_tags()`: Returns a JSONified array of tags used for autocompleting (max # of tags determined by model)

`app/models/product.py` - Handles all product-related database operations.

* `_base_select()`: Internal helper method that holds a block of SQL code that is repeatedly used and fetches the generic product attributes needed (refactored to increase readability)
* `_add_images_and_rows()`: Internal helper method that hydrates images and tags for products.
* `_create_filter_componets()`: Internal helper method that goes through the inputted filters to create the where clauses and params needed for SQL. 
* `get()`: Fetches general product data by `id`.
* `get_all()`: Fetches all general product data.
* `get_all_available()`: Fetches all products whose main inventory has quantity > 0.
* `get_all_available_basic()`: Reduces fetching cost/duration by not hydrating
* `search_available_basic()`: Reduces searching cost/duration by not hydrating
* `search()`: Performs full product search with sorting, filtering, pagination, and hydration.
* `get_highest_k()`: Returns the top-k most expensive products (deprecated).
* `get_total_product_count()`: Fetches the count of products matching a search query + filters (supports pagination).
* `create()`: Validates and creates a new product, saves images, stores tags, and inserts the main seller’s inventory entry.
* `update()`: Validates and updates product fields, replaces or deletes images, updates tags, and refreshes inventory pricing.
* `list_categories()`: Returns all categories from the database (id & name).
* `get_one_products_feedback()`: Fetches all feedback entries for a given product.
* `get_tags_by_search()`: Autocomplete helper that returns matching tags when typing in the search bar.

Images: 

* `app/static/product-images/` - Location of image storing for all products.
* `app/static/sad_basketball` - Static image used for "no results" pages.

Templates:

* `app/templates/product/create_product.html` - Contains the HTML used to create a product.
* `app/templates/product/edit_product.html` - Contains the HTML used to edit a product.
* `app/templates/product/no_product_page.html` - Contains the HTML for when there are no products in search results.
* `app/templates/product/product_search.html` - Contains the HTML for displaying the results of a search and filter.
* `app/templates/product/product_page.html` - Contains the HTML for displaying the content and information of a selected product.
* `app/templates/base.html` - Contains the product search component (search and category picker) as well as a dropdown to access inventory (where seller can create/edit a product).

CSS:

* `app/static/css/product_search.css` - Contains CSS data that is used for classes in `product_search.html`.
* `app/static/css/product_page.css` - Contains CSS data that is used for classes in `product_page.html`.

Database:
* `db/data/Categories.csv`: Stores the data for predefined categories.
* `db/data/ProductImages.csv`: Stores the data for the initial relation of products and their images.
* `db/data/Products.csv`: Stores the data of initial products.
* `db/data/ProductTags.csv`: Stores data of initial relation of products and their tags.
* `db/generated/gen.py`: Stores the script for randomly generating the initial data sets above.
* `db/create.sql`: Stores the table that are ceration upon setup for data above.
* `db/load.sql`: Loads the csv data into the tables.
* `db/triggers.sql`: Allows for auto triggering of updating review data (`review_count` and `review_score`) when a review is added/updated/deleted.

Carts Guru - Ethan Liao
--------------------------------------
Scope: cart operations, checkout, orders, and coupon application (`app/carts.py`, `app/models/carts.py`, `app/models/order.py`, `app/models/coupon.py`).

Routes (`app/carts.py`)
- `GET /cart` renders the cart; if a coupon is in session it re-prices items and shows discounts.
- `POST /cart/update/<iid>` adjusts quantity (0 removes) with inventory bounds.
- `POST /cart/add` JSON/AJAX add-to-cart with quantity/inventory validation.
- `POST /cart/apply_coupon` validates + stores a coupon in session; clears on invalid/expired/prior-use.
- `POST /cart/checkout` calls `Carts.create_order`, passes any coupon, and clears cart/session coupon on success.

Cart model (`app/models/carts.py`)
- `get_user_cart(uid)` returns cart rows with product/inventory metadata.
- `add_to_cart`, `update_quantity`, `remove_item`, `clear_cart` manage rows with inventory checks.
- `create_order(uid, coupon_code=None)` flow:
  - Optionally re-price via `Coupon.apply_to_cart`.
  - Re-check inventory and buyer balance.
  - Insert `Orders` + `OrderItems`, decrement inventory, move buyer funds to sellers, clear cart.
  - Persist `coupon_code`/`discount_amount`; increment coupon usage when applied.

Order model (`app/models/order.py`)
- `seller_order_summaries`/`seller_order_lines` give seller-scoped views and fulfillment data.
- `buyer_order_summaries`/`buyer_order_lines` return buyer views, filter self-purchases, and surface coupon code/discount.
- `fulfill_line`/`cancel_line` enforce seller authorization and update order status; `cancel_line` restores inventory.
- `_update_order_status` rolls up line statuses to order status.

Coupon model (`app/models/coupon.py`)
- `get_by_code` loads and normalizes types; datetimes coerced to UTC-aware.
- `is_valid` checks active flag, validity window, and usage_limit vs. usage_count.
- `apply_to_cart` scopes discounts (`cart`/`product`/`category`), applies percentage discounts per item, returns discounted items + total + coupon info.
- `increment_usage` bumps `usage_count` after successful order use.
Templates
- `buyer_order.html`
Schema notes
- `Coupons`: `code`, percent `discount_value`, `scope` (+ optional `scope_id`), `valid_from`/`valid_until`, `usage_limit`/`usage_count`, `is_active`, `created_at`.
- `Orders`: stores `coupon_code` and `discount_amount` for auditability.

Sellers Guru - Cyril Rikh
--------------------------------------
Tools for sellers to manage products and orders.
- Inventory: browse your catalog, adjust quantities/prices, edit product details, and remove listings. Add new items via the dedicated “Add Product to Inventory” flow or create brand-new products.
- Orders (Seller): view and fulfill/cancel line items you’re responsible for, with clearer action buttons and status badges. Pending lines can be fulfilled or canceled; fulfilled/canceled lines are locked.
- Seller navigation: quick access from the header under “Seller Tools” (Inventory and Orders).
Notes:
- You cannot delete an inventory item that’s still in a buyer’s cart.
- Newly created products appear in the add-to-inventory search immediately.

Social Guru
--------------------------------------

**Ratings & Reviews System** - Complete implementation of product and seller ratings/reviews with search, pagination, and summary statistics.

### Core Files

**`app/product_feedback.py`** - Blueprint for product feedback routes:
\* `all_reviews_search()` - `/social-guru` - Search page to find users by name or ID
\* `search_user_feedback()` - `/social-guru/search` - Handles search form submission (name or ID)
\* `all_reviews(uid)` - `/social-guru/<uid>` - Shows all reviews (product + seller) by a user with pagination (10 per page)
\* `submit_feedback(pid)` - `/product/<pid>/feedback` - Submit or edit product review (GET shows form, POST processes)
\* `delete_feedback(pid)` - `/product/<pid>/feedback/delete` - Delete product review
\* `my_feedback()` - `/my-feedback` - Lists all reviews authored by current user (product + seller), sorted reverse chronologically

**`app/seller_feedback.py`** - Blueprint for seller feedback routes:
\* `submit_feedback(sid)` - `/seller/<sid>/feedback` - Submit or edit seller review (requires user has ordered from seller)
\* `delete_feedback(sid)` - `/seller/<sid>/feedback/delete` - Delete seller review
\* `seller_profile(sid)` - `/seller/<sid>` - Public seller profile page with all reviews, summary ratings, and sorting

**`app/models/product_feedback.py`** - Product feedback model:
\* `get_all_by_pid(pid, sort_by)` - Get all reviews for a product with sorting (date/rating, asc/desc)
\* `get_by_uid_and_pid(uid, pid)` - Get specific user's review for a product
\* `add_or_update_feedback(uid, pid, rating, review_text)` - Create or update review (enforces one review per user per product)
\* `delete_feedback(uid, pid)` - Delete review
\* `get_all_feedback_with_product_info(uid)` - Get all product reviews by a user with product details

**`app/models/seller_feedback.py`** - Seller feedback model:
\* `get_rating_summary(sid)` - Calculate average rating and total count for a seller
\* `get_all_by_sid(sid, sort_by)` - Get all reviews for a seller with sorting (date/rating, asc/desc)
\* `get_by_uid_and_sid(uid, sid)` - Get specific user's review for a seller
\* `add_or_update_feedback(uid, sid, rating, review_text)` - Create or update review (enforces one review per user per seller)
\* `delete_feedback(uid, sid)` - Delete review
\* `has_ordered_from_seller(uid, sid)` - Check if user has ordered from seller (required for review)
\* `get_all_feedback_with_seller_info(uid)` - Get all seller reviews by a user with seller details

**`app/models/user.py`** - User model additions:
\* `search_by_name(name_query, limit)` - Search users by first/last name 

### Templates

| Template | Purpose |
|----------|---------|
| `app/templates/product/product_page.html` | Product detail page with review submission link, summary ratings (average + count), review list with sorting dropdown (by rating/date), clickable reviewer names linking to their profile |
| `app/templates/seller_profile.html` | Public seller profile showing summary ratings, all reviews with sorting, and review submission link (if user has ordered) |
| `app/templates/product_feedback_form.html` | Form to submit/edit/delete product reviews |
| `app/templates/seller_feedback_form.html` | Form to submit/edit/delete seller reviews |
| `app/templates/my_feedback.html` | User's own reviews page (product + seller combined), sorted reverse chronologically, with edit/delete links |
| `app/templates/all_reviews.html` | All reviews by a specific user (product + seller), paginated (10 per page), sorted reverse chronologically |
| `app/templates/all_reviews_search.html` | Search page to find users by name or ID |
| `app/templates/all_reviews_search_results.html` | Results page when multiple users match search query |
| `app/templates/buyer_orders.html` | Order history page with "Rate Seller" links next to each seller |
| `app/templates/account.html` | Account page with "My Reviews" tab linking to `/my-feedback` |

### Database Schema
**`db/create.sql`**:
\* `ProductFeedback` table - `(uid, pid)` unique constraint ensures one review per user per product
\* `SellerFeedback` table - `(uid, sid)` primary key ensures one review per user per seller
\* `Products` table - `review_count` and `review_score` fields for summary statistics (updated via triggers)

### Key Features

**Product Reviews:**
- Single review per user per product (enforced by database constraint)
- Submit/edit/delete from product detail page
- Summary ratings (average + count) displayed on product page
- Review list sortable by rating (high/low) or date (newest/oldest)
- Clickable reviewer names link to their profile page

**Seller Reviews:**
- Single review per user per seller (enforced by database constraint)
- Requires user has ordered from seller (validated before submission)
- Submit/edit/delete links on: order detail page, seller profile page
- Summary ratings (average + count) displayed on seller profile
- Review list sortable by rating (high/low) or date (newest/oldest)

**User Review Management:**
- `/my-feedback` shows all reviews (product + seller) by current user
- Sorted reverse chronologically by default
- Edit/delete links for each review
- Accessible from account page "My Reviews" tab

**Social Guru Search:**
- `/social-guru` - Search users by name or ID
- Name search: case-insensitive partial match on first/last/full name
- ID search: direct lookup by user ID
- Single match: redirects to user's reviews page
- Multiple matches: shows selection page
- User reviews page: paginated (10 per page), shows all product + seller reviews

**Summary Ratings:**
- Products: Average rating and count displayed on product page
- Sellers: Average rating and count displayed on seller profile
- Calculated from review data, updated in real-time

### Routes Summary

**Product Reviews:**
- `/product/<pid>/feedback` - Submit/edit product review
- `/product/<pid>/feedback/delete` - Delete product review

**Seller Reviews:**
- `/seller/<sid>/feedback` - Submit/edit seller review
- `/seller/<sid>/feedback/delete` - Delete seller review
- `/seller/<sid>` - View seller profile with reviews

**User Reviews:**
- `/my-feedback` - View all your reviews (product + seller)
- `/social-guru` - Search for users
- `/social-guru/search` - Process search query
- `/social-guru/<uid>` - View all reviews by a specific user

**Integration Points:**
- Product pages: Review submission, summary ratings, review lists
- Order pages: "Rate Seller" links next to each seller
- Account page: "My Reviews" tab
- Seller profiles: Review submission, summary ratings, review lists
