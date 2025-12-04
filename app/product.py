from flask import render_template, request, jsonify, Blueprint, redirect, url_for
from flask_login import current_user
from .models.product import Product
from .models.product_feedback import ProductFeedback
from .models.inventory import Inventory
import math

bp = Blueprint('product', __name__)

# Gets highest cost items based on input value
@bp.route('/get_highest_cost_k', methods=['GET'])
def get_highest_cost_k():
    # get highestCostProducts based on input
    inputtedVal = request.args.get("val", type=int)
    highestCostProducts = Product.get_highest_k(inputtedVal)
    print(highestCostProducts)
    # return 
    return jsonify(highestCostProducts)

# Gets searches based on search value, category, and sorting
@bp.route('/search/', methods=['GET'])
def search():
    # Get search and trim
    search = request.args.get("search")
    search = search.lstrip().rstrip()

    # Get category ID
    search_cid = request.args.get("categories")

    # If search is blank and categories is all, redirect to previous page or index
    # Users can search by category, but not by all
    if (search == "" and search_cid in (None, "", "All")):
        return redirect(request.referrer or url_for('index.index'))

    # Get filtering Option
    sort_option = request.args.get("sortby")

    # Get total page count
    total_pages = math.ceil(Product.get_total_product_count(search, search_cid) / 50)

    # Get and set proper page number
    page = request.args.get("page", default=1, type=int)
    og_page = page
    if (page < 1): page = 1
    elif (page > total_pages): page = max(1, total_pages)

    products = Product.search(search, search_cid, sort_option, page)

    # If page search is not valid, redirect to the correct start/end page
    if og_page != page:
        return redirect(url_for('product.search',
                                search=search,
                                categories=search_cid,
                                sortby=sort_option,
                                page=page
                                ))

    # No products page if there are no products:
    if not products:
        return render_template('product/no_product_page.html',
                                products=products,
                                search=search,
                                search_cid=search_cid,
                                sort_id=sort_option,
                                page=page,
                                total_pages=total_pages
                               )
        
    # Persistence of search, category, and sort is intended
    return render_template('product/product_search.html',
                           products=products,
                           search=search,
                           search_cid=search_cid,
                           sort_id=sort_option,
                           page=page,
                           total_pages=total_pages
                           )

# Gets product page based on selected product ID
@bp.route('/product/<int:product_id>', methods=['GET'])
def product_page(product_id):
    # get product
    product = Product.get(product_id)

    # get inventory
    inventory = Inventory.get_inventory_for_product(product_id)
    secondary_inventory = [i for i in inventory if i["sid"] != product.main_sid]

    # get feedback
    all_feedback = ProductFeedback.get_all_by_pid(product_id) # get all feedback for the product
    user_feedback = None
    
    # get own feedback
    if current_user.is_authenticated:
        user_feedback = ProductFeedback.get_by_uid_and_pid(current_user.id, product_id)
    
    if product:
      return render_template('product/product_page.html',
                             product_info=product,
                             feedback_form=all_feedback,
                             user_feedback=user_feedback,
                             secondary_inventory=secondary_inventory
                             )
    