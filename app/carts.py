from flask import Blueprint, render_template, request, redirect, url_for, jsonify, flash, current_app, session
from .models.carts import Carts
from .models.user import User
from .models.order import Order
from .models.coupon import Coupon
from flask_login import login_required, current_user

bp = Blueprint('carts', __name__)

@bp.route('/cart', methods=['GET'])
def get_cart():
    if not current_user.is_authenticated:
        return redirect(url_for('users.login'))
    
    uid = current_user.id
    cart = Carts.get_user_cart(uid)
    
    # Apply coupon if one is in session
    coupon_code = session.get('applied_coupon_code')
    discounted_cart = cart
    discount_amount = 0.0
    coupon_info = None
    
    if coupon_code and cart:
        discounted_cart, discount_amount, coupon_info = Coupon.apply_to_cart(cart, coupon_code)
        if discount_amount == 0:
            # Invalid coupon, clear it from session
            session.pop('applied_coupon_code', None)
            coupon_info = None

    print(f"cart {cart}")
    print(f"uid {uid}")
    return render_template('my_cart.html', 
                         cartInfo=discounted_cart if coupon_info else cart, 
                         coupon_info=coupon_info,
                         discount_amount=discount_amount)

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

@bp.route('/cart/apply_coupon', methods=['POST'])
def apply_coupon():
    """Apply a coupon code to the cart."""
    if not current_user.is_authenticated:
        flash('Please login to use coupon codes.', 'warning')
        return redirect(url_for('users.login'))
    
    coupon_code = request.form.get('coupon_code', '').strip().upper()
    
    if not coupon_code:
        session.pop('applied_coupon_code', None)
        flash('Coupon code removed.', 'info')
        return redirect(url_for('carts.get_cart'))
    
    # Validate coupon
    try:
        coupon = Coupon.get_by_code(coupon_code)
    except Exception as e:
        # If there's an error (like table doesn't exist), log it and show error
        flash(f'Error checking coupon: {str(e)}', 'danger')
        return redirect(url_for('carts.get_cart'))
    
    if not coupon:
        session.pop('applied_coupon_code', None)
        # Check if coupons table exists and has data
        try:
            all_coupons = current_app.db.execute("SELECT code FROM Coupons LIMIT 5")
            if all_coupons:
                available_codes = [c[0] for c in all_coupons]
                flash(f'Invalid coupon code: {coupon_code}. Available codes: {", ".join(available_codes[:3])}...', 'danger')
            else:
                flash(f'Invalid coupon code: {coupon_code}. No coupons found in database.', 'danger')
        except Exception:
            flash(f'Invalid coupon code: {coupon_code}. Please check the code and try again.', 'danger')
        return redirect(url_for('carts.get_cart'))
    
    # Prevent reusing the same coupon after it has been used on an order by this user
    prior_use = current_app.db.execute(
        """
        SELECT 1
        FROM Orders
        WHERE buyer_id = :uid AND UPPER(coupon_code) = :code
        LIMIT 1
        """,
        uid=current_user.id,
        code=coupon_code
    )
    if prior_use:
        session.pop('applied_coupon_code', None)
        flash('You have already used this coupon on a previous order.', 'warning')
        return redirect(url_for('carts.get_cart'))

    if not coupon.is_valid():
        session.pop('applied_coupon_code', None)
        # Provide more specific error message
        if not coupon.is_active:
            flash('This coupon is no longer active.', 'danger')
        elif coupon.usage_limit and coupon.usage_count >= coupon.usage_limit:
            flash('This coupon has reached its usage limit.', 'danger')
        else:
            flash('This coupon is not valid or has expired.', 'danger')
        return redirect(url_for('carts.get_cart'))
    
    # Check if cart meets minimum purchase requirement
    cart = Carts.get_user_cart(current_user.id)
    if cart:
        cart_total = sum(float(item['price']) * item['quantity'] for item in cart)
        if cart_total < coupon.min_purchase:
            session.pop('applied_coupon_code', None)
            flash(f'This coupon requires a minimum purchase of ${coupon.min_purchase:.2f}.', 'warning')
            return redirect(url_for('carts.get_cart'))
    
    # Apply coupon
    session['applied_coupon_code'] = coupon_code
    flash(f'Coupon "{coupon_code}" applied successfully!', 'success')
    return redirect(url_for('carts.get_cart'))

@bp.route('/cart/add', methods=['POST'])
def add_to_cart():
    """AJAX endpoint for adding items to a cart."""
    if not current_user.is_authenticated:
        return jsonify({"success": False, "error": "login_required"}), 401

    uid = current_user.id

    # Support JSON requests only for AJAX
    data = request.get_json()
    if not data:
        return jsonify({"success": False, "error": "invalid_request"}), 400

    inventory_id = data.get("inventory_id")
    quantity = data.get("quantity", 1)

    try:
        inventory_id = int(inventory_id)
        quantity = int(quantity)
    except:
        return jsonify({"success": False, "error": "invalid_input"}), 400
    
    if quantity <= 0:
        return jsonify({"success": False, "error": "bad_quantity"}), 400

    success = Carts.add_to_cart(uid, inventory_id, quantity)

    return jsonify({"success": success})
    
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

    # Get applied coupon from session
    coupon_code = session.get('applied_coupon_code')
    
    order_id, error = Carts.create_order(current_user.id, coupon_code=coupon_code)

    if error:
        flash(error, 'danger')
        return redirect(url_for('carts.get_cart'))

    # Clear coupon from session after successful order
    session.pop('applied_coupon_code', None)
    
    flash(f"Order #{order_id} placed successfully!", "success")
    return redirect(url_for('carts.buyer_orders'))