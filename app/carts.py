from flask import Blueprint, render_template, request
from .models.carts import Carts
from flask_login import login_required, current_user

bp = Blueprint('carts', __name__)

@login_required
@bp.route('/cart', methods=['GET'])
def get_cart():
    uid = current_user.id
    cart = Carts.get_user_cart(uid)

    print(f"cart {cart}")
    print(f"uid {uid}")
    return render_template('my_cart.html', cartInfo = cart)
