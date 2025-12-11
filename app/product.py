from flask import render_template, request, jsonify, flash, Blueprint, redirect, url_for
from flask_login import current_user, login_required
from .models.product import Product
from .models.purchase import Purchase

from .models.product_feedback import ProductFeedback
from .models.inventory import Inventory
import math
from .models.user import User
from functools import wraps
from flask import current_app as app
import json

"""
Module: product.py
Purpose:
    - Defines all product-related Flask routes: searching, viewing details, creating,
      and editing products.
    - Handles pagination for sellers and reviews, AJAX responses for incremental loading.
    - Contains server-side validation for product creation and editing.
    - Interfaces with Product, Inventory, User, and ProductFeedback models.

Notes:
    - This file complements the templates by managing backend logic and
      coordinating DB interactions.
"""

bp = Blueprint('product', __name__)

# Decorator to restrict access to seller-only pages
def _seller_required(f):
    """
    Decorator to ensure user is logged in AND is a seller.
    Prevents unauthorized access to seller-only routes.
    """
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        # Prevent non-sellers from accessing restricted routes
        if not current_user.is_seller:
            flash('You must be a seller to access this page.', 'danger')
            return redirect(url_for('index.index'))
        return f(*args, **kwargs)
    return decorated_function


@bp.route('/get_highest_cost_k', methods=['GET'])
def get_highest_cost_k():
    """
    Gets highest cost item based on input value
    """
    # Read user-provided "val" indicating how many highest-cost items to retrieve
    inputtedVal = request.args.get("val", type=int)
    highestCostProducts = Product.get_highest_k(inputtedVal)
    print(highestCostProducts)
    # Return highest cost products as JSON for API consumers
    return jsonify(highestCostProducts)

# Gets searches based on search value, category, and sorting
@bp.route('/search/', methods=['GET'])
def search():
    # Extract raw search term
    search = request.args.get("search")
    search = search.lstrip().rstrip()

    # Get category ID
    search_cid = request.args.get("categories")

    # If user submits empty search with no category refinement, redirect safely
    if (search == "" and search_cid in (None, "", "All")):
        return redirect(request.referrer or url_for('index.index'))

    # Get sorting Option
    sort_option = request.args.get("sortby")

    # Parse dynamic filter inputs (tags, review count, category, etc.)
    raw = request.args
    filters = {}

    for key in raw:
        if key.startswith("filters["):
            fname = key[8:-1]
            val = raw.get(key)

            # Normalize blank or literal "None"
            if val in (None, "", "None"):
                filters[fname] = None
                continue

            # TAGS FILTER – convert string → real list
            if fname == "tags":
                # Case 1: value is a stringified list: "['major']"
                if val.startswith("[") and val.endswith("]"):
                    import ast
                    try:
                        filters[fname] = ast.literal_eval(val)
                    except:
                        filters[fname] = []
                # Case 2: comma-separated "major,tools"
                else:
                    filters[fname] = [t for t in val.split(",") if t]
                continue

            # REVIEW_COUNT – ensure proper int
            if fname == "review_count":
                try:
                    filters[fname] = int(val)
                except:
                    filters[fname] = None
                continue

            # DEFAULT – set other filter values
            filters[fname] = val

    # Count total products *matching filters* for pagination
    total_count = Product.get_total_product_count(search, search_cid, filters)
    total_pages = math.ceil(total_count / 50)

    # Get and set proper page number
    page = request.args.get("page", default=1, type=int)
    og_page = page
    if (page < 1): page = 1
    elif (page > total_pages): page = max(1, total_pages)
    
    # Fetch product results for the current page
    products = Product.search(search, search_cid, sort_option, page, filters)
    
    # Check if ANY products exist before filtering to show correct empty page behavior
    any_products_at_all = Product.search(search, search_cid)

    # If page search is not valid, redirect to the correct start/end page
    if og_page != page:
        return redirect(url_for('product.search',
                                search=search,
                                categories=search_cid,
                                sortby=sort_option,
                                page=page,
                                filters=filters,
                                total_count=total_count
                                ))

    # Render appropriate results or no-results page
    # No products page if there are no products:
    if not any_products_at_all:
        return render_template('product/no_product_page.html',
                                products=products,
                                search=search,
                                search_cid=search_cid,
                                sort_id=sort_option,
                                page=page,
                                total_pages=total_pages,
                                filters=filters,
                                total_count=total_count
                               )
        
    # Persistence of search, category, and sort is intended
    # Render appropriate results or no-results page
    return render_template('product/product_search.html',
                           products=products,
                           search=search,
                           search_cid=search_cid,
                           sort_id=sort_option,
                           page=page,
                           total_pages=total_pages,
                           filters=filters,
                           total_count=total_count
                           )

# Gets product page based on selected product ID
@bp.route('/product/<int:product_id>', methods=['GET'])
def product_page(product_id, search='', search_cid='All'):
    # Fetch full product details including category, price, tags, and images
    product = Product.get(product_id)

    search = request.args.get("search", search)
    search_cid = request.args.get("search_cid", search_cid)

    # Determine main seller’s display name
    seller = User.get(product.main_sid)
    if seller:
        seller_name = seller.firstname + " " + seller.lastname
    else:
        seller_name = ''

    # Paginate secondary sellers (5 per page) and support AJAX expansion
    inventory = Inventory.get_inventory_for_product(product_id)
    secondary_inventory = [i for i in inventory if i["sid"] != product.main_sid and i["quantity"] > 0]
    
    # each page is 5
    inventory_page = request.args.get("inventory_page", default = 1, type=int)
    inventory_start_idx = (inventory_page - 1) * 5
    inventory_end_idx = inventory_start_idx + 5

    concat_inventory = secondary_inventory[inventory_start_idx:inventory_end_idx]
    is_more_inventory = inventory_end_idx < len(secondary_inventory)

    if request.args.get("ajax") == "inventory":
        return jsonify({
            "inventory_rows": concat_inventory,
            "is_more_inventory": is_more_inventory
        })

    # Get sort parameter for reviews
    review_sort = request.args.get("review_sort", default="date", type=str)
    if review_sort not in ['date', 'rating', 'rating_asc', 'date_asc']:
        review_sort = 'date'
    
    # Paginate product reviews (10 per page)
    all_feedback = ProductFeedback.get_all_by_pid(product_id, sort_by=review_sort) # get all feedback for the product

    feedback_page = request.args.get("feedback_page", default = 1, type=int)
    feedback_start_idx = (feedback_page - 1) * 10
    feedback_end_idx = feedback_start_idx + 10

    concat_feedback = all_feedback[feedback_start_idx:feedback_end_idx]
    is_more_feedback = feedback_end_idx < len(all_feedback)

    if request.args.get("ajax") == "feedback":
        # Re-fetch with sort parameter for AJAX requests
        ajax_review_sort = request.args.get("review_sort", default="date", type=str)
        if ajax_review_sort not in ['date', 'rating', 'rating_asc', 'date_asc']:
            ajax_review_sort = 'date'
        all_feedback_ajax = ProductFeedback.get_all_by_pid(product_id, sort_by=ajax_review_sort)
        feedback_start_idx_ajax = (feedback_page - 1) * 10
        feedback_end_idx_ajax = feedback_start_idx_ajax + 10
        concat_feedback_ajax = all_feedback_ajax[feedback_start_idx_ajax:feedback_end_idx_ajax]
        is_more_feedback_ajax = feedback_end_idx_ajax < len(all_feedback_ajax)
        
        return jsonify({
            "feedback_rows": [
                {
                    "id": row[0],
                    "uid": row[1],
                    "pid": row[2],
                    "rating": row[3],
                    "review_text": row[4],
                    "time_submitted": row[5].isoformat(),
                    "product_name": row[6],
                    "firstname": row[7],
                    "lastname": row[8]
                }
                for row in concat_feedback_ajax
            ],
            "is_more_feedback": is_more_feedback_ajax
        })

    # If logged in, show user's previous review (if exists) and purchase status
    user_feedback = None
    has_purchased = False

    if current_user.is_authenticated:
        user_feedback = ProductFeedback.get_by_uid_and_pid(current_user.id, product_id)
        has_purchased = Purchase.has_purchased_product(current_user.id, product_id)

    # Calculate product rating summary
    product_rating_summary = {
        'review_count': product.review_count or 0,
        'avg_rating': (product.review_score / product.review_count) if (product.review_count and product.review_count > 0) else 0.0
    }
    
    # Render product detail page with seller, inventory, and review data
    if product:
      return render_template('product/product_page.html',
                             product_info=product,
                             feedback_form=concat_feedback,
                             user_feedback=user_feedback,
                             secondary_inventory=concat_inventory,
                             is_more_inventory=is_more_inventory,
                             inventory_page=inventory_page,
                             seller_name=seller_name,
                             is_more_feedback=is_more_feedback,
                             feedback_page=feedback_page,
                             review_sort=review_sort,
                             rating_summary=product_rating_summary,
                             has_purchased=has_purchased,
                             search=search,
                             search_cid=search_cid
                             )

@bp.route('/products/create', methods=['GET', 'POST'])
@_seller_required
def create_product():
    """
    Allow sellers to create new products.
    Validates name uniqueness and required fields.
    """
    categories = Product.list_categories()
    # Handle form submission to create a product
    if request.method == 'POST':
        try:
            # Get product name
            name = request.form.get('name', '').strip()

            # Get product description
            description = request.form.get('description').strip()

            # Get seller's price
            price = float(request.form.get('price', '0'))

            # Collect uploaded images (validated in model)
            images = request.files.getlist('images')

            # Get category
            cid = int(request.form.get('cid'))
            
            # Get Tags
            tags = request.form.get('tags', '')
            formatted_tags = [tag.strip() for tag in tags.split(',') if tag.strip()]
            # Validate each tag meets length constraints
            for t in tags:
                if len(t) > 30:
                    flash("Tags cannot be more than 30 characters")
                    return redirect(request.url)

            
            product = Product.create(
                name=name,
                description=description,
                price=price,
                main_sid=current_user.id,
                image_urls=images,
                cid=cid,
                tags=formatted_tags
            )
            
            # On success, redirect seller to inventory page
            flash(f'Product "{product.name}" created successfully!', 'success')
            return redirect(url_for('sellers.seller_inventory'))
        except ValueError as e:
            flash(str(e), 'danger')
        except Exception as e:
            flash(f'Error creating product: {str(e)}', 'danger')
        
    return render_template('product/create_product.html', categories=categories)

@bp.route('/products/<int:product_id>/edit', methods=['GET', 'POST'])
@_seller_required
def edit_product(product_id):
    """
    Edit an existing product (creator-only).
    """
    # Redirect if product does not exist
    product = Product.get(product_id)
    if not product:
        flash('Product not found', 'danger')
        return redirect(url_for('sellers.seller_inventory'))
    # Only the creator of the product may edit it
    if (getattr(product, 'main_sid', None)) != current_user.id:
        flash('Only the creator can edit this product.', 'danger')
        return redirect(url_for('sellers.seller_inventory'))

    categories = Product.list_categories()

    if request.method == 'POST':
        try:
            name = request.form.get('name', '').strip()
            description = request.form.get('description', '').strip()
            cid = int(request.form.get('cid'))

            # Parse and validate tags similar to creation flow
            tags = request.form.get('tags', '')
            formatted_tags = [tag.strip() for tag in tags.split(',') if tag.strip()]
            for t in tags:
                if len(t) > 30:
                    flash("Tags cannot be more than 30 characters")
                    return redirect(request.url)
            print(f"formatted_tags: {formatted_tags}")

            # Convert price to float, erroring if not a number
            try:
                price_raw = request.form.get('price', '').strip()
                price = float(price_raw)
            except ValueError:
                flash("Price must be a valid number", "danger")
                return redirect(request.url)

            # Determine which existing images should be removed by the seller
            images = request.files.getlist('images')
            images_to_delete = request.form.getlist("delete_images")
            print(f"images: {images}, images_delete: {images_to_delete}")
            Product.update(
                product_id,
                current_user.id,
                name=name,
                description=description,
                image_urls=images,
                cid=cid,
                price=price,
                tags=formatted_tags,
                delete_images = images_to_delete
            )
            # If update succeeds, notify and redirect
            flash('Product updated successfully.', 'success')
            return redirect(url_for('sellers.seller_inventory'))
        except ValueError as e:
            flash(str(e), 'danger')
        except PermissionError as e:
            flash(str(e), 'danger')
        except Exception as e:
            flash(f'Error updating product: {str(e)}', 'danger')

    return render_template('product/edit_product.html', product=product, categories=categories)

@bp.route('/tags', methods=['GET'])
def search_tags():
    """ Search tags for autocompleting """

    query = request.args.get("query", "")
    # Retrieve list of tag strings matching query for autocomplete
    rows = Product.get_tags_by_search(query)
    return jsonify([r[0] for r in rows])