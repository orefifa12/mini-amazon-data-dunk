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
| File | Purpose |
| --- | --- |
| `app/product.py` | Blueprint owning all product routes: `/search` (filters, pagination, AJAX loaders), `/product/<id>` (detail view showing seller inventory and reviews), `/get_highest_cost_k`, plus seller-only create/edit helpers. |
| `app/templates/product/product_search.html` | Main search results page; renders sort controls, category filter, tags filter, pagination links, and binds to the AJAX endpoints exposed in `product.py`. |
| `app/templates/product/product_page.html` | Product detail view showing hero info, pricing, inventory table, review list, and the “load more” interactions for sellers & feedback. |
| `app/templates/product/no_product_page.html` | Displayed when a valid search returns zero rows, explaining that no items matched current filters. |
| `app/templates/product/create_product.html` / `edit_product.html` | Seller-facing forms surfaced from `product.py` for creating or editing their listings. |
| `app/static/css/product_search.css` | Styling for the search results grid, filters panel, and responsive layout unique to the search experience. |
| `app/static/css/product_page.css` | Styling for the product detail page, review cards, and seller inventory list. |
| `app/templates/base.html` | Houses the shared navigation bar/search form; categories dropdown uses the `inject_categories()` context processor defined in `app/__init__.py` to feed product filtering everywhere. |

Carts Guru
--------------------------------------

Sellers Guru
--------------------------------------

Social Guru
--------------------------------------
