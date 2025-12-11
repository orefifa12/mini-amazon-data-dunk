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

Users Guru
--------------------------------------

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

Carts Guru
--------------------------------------

Sellers Guru
--------------------------------------
Tools for sellers to manage products and orders.
- Inventory: browse your catalog, adjust quantities/prices, edit product details, and remove listings. Add new items via the dedicated “Add Product to Inventory” flow or create brand-new products.
- Orders (Seller): view and fulfill/cancel line items you’re responsible for, with clearer action buttons and status badges. Pending lines can be fulfilled or canceled; fulfilled/canceled lines are locked.
- Seller navigation: quick access from the header under “Seller Tools” (Inventory and Orders).
Notes:
- You cannot delete an inventory item that’s still in a buyer’s cart; set quantity to 0 or ask the buyer to remove it first.
- Newly created products appear in the add-to-inventory search immediately.

Social Guru
--------------------------------------
