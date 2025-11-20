from flask import render_template, request, jsonify, Blueprint
from flask_login import current_user
from .models.product import Product

bp = Blueprint('product', __name__)

@bp.route('/get_highest_cost_k', methods=['GET'])
def get_highest_cost_k():
    # get highestCostProducts based on input
    inputtedVal = request.args.get("val", type=int)
    highestCostProducts = Product.get_highest_k(inputtedVal)
    print(highestCostProducts)
    # return 
    return jsonify(highestCostProducts)

@bp.route('/search/', methods=['GET'])
def search():
    search = request.args.get("search")
    products = Product.search(search)
    return render_template('product/product_search.html',
                           products=products,
                           search=search
                           )

@bp.route('/product/<int:product_id>', methods=['GET'])
def product_page(product_id):
    product = Product.get(product_id)
    if product:
      return render_template('product/product_page.html',
                             product=product
      )
    