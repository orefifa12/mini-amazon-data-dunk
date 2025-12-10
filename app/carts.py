from flask import Blueprint, render_template, request, redirect, url_for, jsonify, flash, current_app
from .models.carts import Carts
from .models.user import User
from .models.order import Order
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

@bp.route('/cart/add', methods=['POST'])
def add_to_cart():
    """
    API endpoint to add items to cart.
    Accepts JSON or form data with 'inventory_id' and optional 'quantity' (defaults to 1).
    Returns JSON response.
    """
    if not current_user.is_authenticated:
        return jsonify({'success': False, 'error': 'Authentication required'}), 401
    
    uid = current_user.id
    
    # Get data from JSON or form
    if request.is_json:
        data = request.get_json()
        inventory_id = data.get('inventory_id')
        quantity = data.get('quantity', 1)
    else:
        inventory_id = request.form.get('inventory_id')
        quantity = request.form.get('quantity', 1)
    
    # Validate inputs
    if not inventory_id:
        return jsonify({'success': False, 'error': 'inventory_id is required'}), 400
    
    try:
        inventory_id = int(inventory_id)
        quantity = int(quantity)
    except (ValueError, TypeError):
        return jsonify({'success': False, 'error': 'inventory_id and quantity must be integers'}), 400
    
    if quantity <= 0:
        return jsonify({'success': False, 'error': 'quantity must be greater than 0'}), 400
    
    # Add to cart
    success = Carts.add_to_cart(uid, inventory_id, quantity)
    
    if success:
        return jsonify({'success': True, 'message': 'Item added to cart successfully'}), 200
    else:
        return jsonify({'success': False, 'error': 'Failed to add item. Check inventory availability.'}), 400
    
@bp.route('/orders', methods=['GET'])
def buyer_orders():
    """
    Display buyer's order history.
    Shows all orders placed by the current user.
    """
    if not current_user.is_authenticated:
        return redirect(url_for('users.login'))

    uid = current_user.id
    q = request.args.get('q', '').strip()
    page = max(1, int(request.args.get('page', 1)))
    page_size = 20

    summaries = Order.buyer_order_summaries(
        uid,
        q=q,
        limit=page_size,
        offset=(page - 1) * page_size
    )

    return render_template('buyer_orders.html',
                           summaries=summaries,
                           q=q,
                           page=page)

@bp.route('/cart/checkout', methods=['POST'])
def checkout():
    '''
    Checks-out the cart.
    '''
    if not current_user.is_authenticated:
        return redirect(url_for('users.login'))

    order_id, error = Carts.create_order(current_user.id)

    if error:
        flash(error, 'danger')
        return redirect(url_for('carts.get_cart'))

    flash(f"Order #{order_id} placed successfully!", "success")
    return redirect(url_for('carts.buyer_orders'))