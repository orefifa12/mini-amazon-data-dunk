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
