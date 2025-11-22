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

@bp.route('/cart/increment/<int:inventory_id>', methods=['POST'])
def increment_quantity(inventory_id):
    if not current_user.is_authenticated:
        return redirect(url_for('users.login'))
    
    uid = current_user.id
    # Get current quantity and increment by 1
    cart = Carts.get_user_cart(uid)
    current_item = next((item for item in cart if item['iid'] == inventory_id), None)
    
    if current_item:
        new_quantity = current_item['quantity'] + 1
        # Check if we exceed available inventory
        if new_quantity <= current_item['available']:
            Carts.update_quantity(uid, inventory_id, new_quantity)
    
    return redirect(url_for('carts.get_cart'))

@bp.route('/cart/decrement/<int:inventory_id>', methods=['POST'])
def decrement_quantity(inventory_id):
    if not current_user.is_authenticated:
        return redirect(url_for('users.login'))
    
    uid = current_user.id
    # Get current quantity and decrement by 1
    cart = Carts.get_user_cart(uid)
    current_item = next((item for item in cart if item['iid'] == inventory_id), None)
    
    if current_item:
        new_quantity = current_item['quantity'] - 1
        Carts.update_quantity(uid, inventory_id, new_quantity)  # This will remove if <= 0
    
    return redirect(url_for('carts.get_cart'))
