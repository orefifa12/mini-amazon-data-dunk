from flask import render_template, request, jsonify, Blueprint, redirect, url_for
from flask_login import current_user
from .models.product import Product
from .models.product_feedback import ProductFeedback
from .models.inventory import Inventory
import math
from .models.user import User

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

    # get main seller name
    seller = User.get(product.main_sid)
    if seller:
        seller_name = seller.firstname + " " + seller.lastname
    else:
        seller_name = ''

    # get inventory and paginate
    inventory = Inventory.get_inventory_for_product(product_id)
    secondary_inventory = [i for i in inventory if i["sid"] != product.main_sid]
    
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

    # get feedback and paginate (by 10)
    all_feedback = ProductFeedback.get_all_by_pid(product_id) # get all feedback for the product

    feedback_page = request.args.get("feedback_page", default = 1, type=int)
    feedback_start_idx = (feedback_page - 1) * 10
    feedback_end_idx = inventory_start_idx + 10

    concat_feedback = all_feedback[feedback_start_idx:feedback_end_idx]
    is_more_feedback = feedback_end_idx < len(all_feedback)
    if request.args.get("ajax") == "feedback":
        return jsonify({
            "feedback_rows": concat_feedback,
            "is_more_feedback": is_more_feedback
        })

    # get own feedback
    user_feedback = None
    if current_user.is_authenticated:
        user_feedback = ProductFeedback.get_by_uid_and_pid(current_user.id, product_id)
    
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
                             feedback_page=feedback_page
                             )
    