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
* `_add_images_and_rows()`: An internal helper method that 
* `_create_filter_componets()`
* `get()`
* `get_all()`
* `get_all_available()`
* `get_all_available_basic()`
* `search()`
* `get_highest_k()`
* `get_total_product_count()`
* `create()`
* `update()`
* `list_categories()`
* `get_one_products_feedback()`
* `get_tags_by_search()`

| `app/templates/product/product_search.html` / `app/static/css/product_search.css` | Main search results page; renders sort controls, category filter, tags filter, pagination links, and binds to the AJAX endpoints exposed in `product.py`. |

| `app/templates/product/product_page.html` / `app/static/css/product_page.css` | Product detail view showing hero info, pricing, inventory table, review list, and the “load more” interactions for sellers & feedback. |

| `app/templates/product/no_product_page.html` | Displayed when a valid search returns zero rows, explaining that no items matched current filters. |

| `app/templates/product/create_product.html` / `edit_product.html` | Seller-facing forms surfaced from `product.py` for creating or editing their listings. |

| `app/templates/base.html` | Houses the shared navigation bar/search form; categories dropdown uses the `inject_categories()` context processor defined in `app/__init__.py` to feed product filtering everywhere. |

Carts Guru
--------------------------------------

Sellers Guru
--------------------------------------

Social Guru
--------------------------------------
