from flask import render_template, request, jsonify
from flask_login import current_user
import datetime

from .models.product import Product
from .models.purchase import Purchase
from .models.product_feedback import ProductFeedback

from flask import Blueprint
bp = Blueprint('index', __name__)

@bp.route('/')
def index():
    # get all available products for sale:
    products = Product.get_all(True)
    # setup for initial top 5 most exensive products
    highestCostProducts = Product.get_highest_k(5)
    # find the products current user has bought:
    if current_user.is_authenticated:
        purchases = Purchase.get_all_by_uid_since(
            current_user.id, datetime.datetime(1980, 9, 14, 0, 0, 0))
    else:
        purchases = None
    # render the page by adding information to the index.html file
    return render_template('index.html',
                           avail_products=products,
                           purchase_history=purchases,
                           highest_cost_products=highestCostProducts
                           )

@bp.route('/get_highest_cost_k')
def get_highest_cost_k():
    # get highestCostProducts based on input
    inputtedVal = request.args.get("val", type=int)
    highestCostProducts = Product.get_highest_k(inputtedVal)
    print(highestCostProducts)
    # return 
    return jsonify(highestCostProducts)

@bp.route('/product/<int:pid>')
def product(pid):
    product = Product.get(pid) # get the product information
    all_feedback = ProductFeedback.get_all_by_pid(pid) # get all feedback for the product
    user_feedback = None
    if current_user.is_authenticated:
        user_feedback = ProductFeedback.get_by_uid_and_pid(current_user.id, pid)
    return render_template('product.html',
                            product_info=product,
                            feedback_form=all_feedback,
                            user_feedback=user_feedback)