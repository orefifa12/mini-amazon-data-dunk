from flask import Blueprint, render_template, request, redirect, url_for
from .models.carts import Carts
from flask_login import login_required, current_user

bp = Blueprint('carts', __name__)

@bp.route('/cart', methods=['GET'])
def get_cart():
    if not current_user.is_authenticated:
        return redirect(url_for('users.login'))
    
    uid = current_user.id
    cart = Carts.get_user_cart(uid)

    print(f"cart {cart}")
    print(f"uid {uid}")
    return render_template('my_cart.html', cartInfo = cart)

@bp.route('/cart/update/<int:inventory_id>', methods=['POST'])
def update_quantity(inventory_id):
    if not current_user.is_authenticated:
        return redirect(url_for('users.login'))
    
    uid = current_user.id
    # Get the quantity from the form
    try:
        new_quantity = int(request.form.get('quantity', 0))
    except (ValueError, TypeError):
        return redirect(url_for('carts.get_cart'))
    
    # Get current cart to validate against available inventory
    cart = Carts.get_user_cart(uid)
    current_item = next((item for item in cart if item['iid'] == inventory_id), None)
    
    if current_item:
        # Validate: can't exceed available inventory, must be >= 0
        # Setting to 0 will remove the item (handled by update_quantity)
        if 0 <= new_quantity <= current_item['available']:
            Carts.update_quantity(uid, inventory_id, new_quantity)
    
    return redirect(url_for('carts.get_cart'))
