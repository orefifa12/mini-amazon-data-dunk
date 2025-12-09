from flask import Blueprint, render_template, request, redirect, url_for, jsonify, flash, current_app
from .models.carts import Carts
from .models.user import User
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
    
    from .models.order import Order
    
    uid = current_user.id
    q = request.args.get('q', '').strip()
    page = max(1, int(request.args.get('page', 1)))
    page_size = 20
    
    # TODO: Add Order.buyer_order_summaries() method
    # For now, using placeholder - will use: Order.buyer_order_summaries(uid, q=q, limit=page_size, offset=(page-1)*page_size)
    summaries = []
    
    return render_template('buyer_orders.html', 
                         summaries=summaries, 
                         q=q, 
                         page=page)

@bp.route('/cart/checkout', methods=['POST'])
def checkout():
    """
    Process checkout: validate inventory and balance, create order, update balances and inventory, clear cart.
    """
    if not current_user.is_authenticated:
        return redirect(url_for('users.login'))
    
    uid = current_user.id
    
    # Get cart items
    cart = Carts.get_user_cart(uid)
    
    if not cart:
        flash('Your cart is empty.', 'warning')
        return redirect(url_for('carts.get_cart'))
    
    # Get buyer's current balance
    buyer = User.get(uid)
    if not buyer:
        flash('User not found.', 'danger')
        return redirect(url_for('carts.get_cart'))
    
    buyer_balance = float(buyer.balance) if buyer.balance else 0.0
    
    # Step 1: Validate inventory quantities (re-check current state)
    total_cost = 0.0
    seller_totals = {}  # Track how much each seller should receive
    
    for item in cart:
        # Re-check inventory quantity
        inventory_check = current_app.db.execute(
            """
            SELECT quantity, price, sid FROM Inventory WHERE id = :iid
            """,
            iid=item['iid']
        )
        
        if not inventory_check:
            flash(f"Item '{item['name']}' is no longer available.", 'danger')
            return redirect(url_for('carts.get_cart'))
        
        available_qty, current_price, seller_id = inventory_check[0]
        
        # Check if quantity is still sufficient
        if item['quantity'] > available_qty:
            flash(f"Insufficient inventory for '{item['name']}'. Only {available_qty} available.", 'danger')
            return redirect(url_for('carts.get_cart'))
        
        # Calculate item total
        item_total = float(current_price) * item['quantity']
        total_cost += item_total
        
        # Track seller totals
        if seller_id not in seller_totals:
            seller_totals[seller_id] = 0.0
        seller_totals[seller_id] += item_total
    
    # Step 2: Validate buyer balance
    if buyer_balance < total_cost:
        flash(f'Insufficient balance. You have ${buyer_balance:.2f}, but need ${total_cost:.2f}.', 'danger')
        return redirect(url_for('carts.get_cart'))
    
    # Step 3: Create Order
    # Get shipping info from user (use address or defaults)
    user_address = buyer.address or ''
    # Parse address or use defaults
    ship_name = f"{buyer.firstname} {buyer.lastname}"
    ship_addr1 = user_address if user_address else ''
    ship_city = ''
    ship_state = 'NC'
    ship_postal = ''
    ship_country = 'US'
    
    order_rows = current_app.db.execute(
        """
        INSERT INTO Orders (buyer_id, ship_name, ship_addr1, ship_city, ship_state, ship_postal, ship_country, status)
        VALUES (:buyer_id, :ship_name, :ship_addr1, :ship_city, :ship_state, :ship_postal, :ship_country, 'pending')
        RETURNING id
        """,
        buyer_id=uid,
        ship_name=ship_name,
        ship_addr1=ship_addr1,
        ship_city=ship_city,
        ship_state=ship_state,
        ship_postal=ship_postal,
        ship_country=ship_country
    )
    
    if not order_rows:
        flash('Failed to create order.', 'danger')
        return redirect(url_for('carts.get_cart'))
    
    order_id = order_rows[0][0]
    
    # Step 4: Create OrderItems and update inventory
    line_no = 1
    for item in cart:
        # Get current inventory info
        inv_info = current_app.db.execute(
            """
            SELECT sid, price FROM Inventory WHERE id = :iid
            """,
            iid=item['iid']
        )
        seller_id, unit_price = inv_info[0]
        
        # Create OrderItem
        current_app.db.execute(
            """
            INSERT INTO OrderItems (order_id, line_no, seller_id, product_id, quantity, unit_price, status)
            VALUES (:order_id, :line_no, :seller_id, :product_id, :quantity, :unit_price, 'pending')
            """,
            order_id=order_id,
            line_no=line_no,
            seller_id=seller_id,
            product_id=item['pid'],
            quantity=item['quantity'],
            unit_price=unit_price
        )
        
        # Decrease inventory quantity
        current_app.db.execute(
            """
            UPDATE Inventory
            SET quantity = quantity - :qty
            WHERE id = :iid
            """,
            qty=item['quantity'],
            iid=item['iid']
        )
        
        line_no += 1
    
    # Step 5: Update balances
    # Decrease buyer balance
    current_app.db.execute(
        """
        UPDATE Users
        SET balance = balance - :amount
        WHERE id = :uid
        """,
        amount=total_cost,
        uid=uid
    )
    
    # Increase each seller's balance
    for seller_id, amount in seller_totals.items():
        current_app.db.execute(
            """
            UPDATE Users
            SET balance = balance + :amount
            WHERE id = :sid
            """,
            amount=amount,
            sid=seller_id
        )
    
    # Step 6: Clear cart
    Carts.clear_cart(uid)
    
    flash(f'Order #{order_id} placed successfully!', 'success')
    return redirect(url_for('carts.buyer_orders'))
