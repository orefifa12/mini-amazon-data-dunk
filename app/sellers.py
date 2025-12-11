from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
import math
from flask_login import login_required, current_user
from functools import wraps
from .models.inventory import Inventory
from .models.product import Product
from sqlalchemy.exc import IntegrityError
from psycopg2.errors import ForeignKeyViolation

bp = Blueprint('sellers', __name__)


def seller_required(f):
    """
    Decorator to ensure user is logged in AND is a seller.
    Prevents unauthorized access to seller-only routes.
    """
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_seller:
            flash('You must be a seller to access this page.', 'danger')
            return redirect(url_for('index.index'))
        return f(*args, **kwargs)
    return decorated_function


@bp.route('/seller/inventory', methods=['GET'])
@seller_required
def seller_inventory():
    """
    Display seller's inventory with all products they're selling.
    Shows quantity and seller-specific prices.
    """
    sid = current_user.id
    page = max(1, int(request.args.get('page', 1)))
    page_size = 50

    total_inventory = Inventory.count_for_seller(sid)
    total_pages = max(1, math.ceil(total_inventory / page_size))
    if page > total_pages:
        page = total_pages

    offset = (page - 1) * page_size
    
    # Get current inventory with quantities and prices
    rows = Inventory.list_with_quantity(sid, limit=page_size, offset=offset)
    products = [
        {
            'id': r[0],
            'name': r[1],
            'base_price': r[2],
            'quantity': r[3],
            'seller_price': r[4],  # seller-specific price
            'available': (r[3] or 0) > 0,
        } for r in rows
    ]
    
    return render_template('seller_inventory.html', 
                         products=products, 
                         page=page,
                         total_pages=total_pages,
                         total_inventory=total_inventory)


@bp.route('/seller/inventory/add', methods=['GET', 'POST'])
@seller_required
def add_inventory():
    """
    Add a product to seller's inventory.
    Requires: product_id, quantity. Price optional (defaults to base price).
    Prevents duplicates and validates inputs.
    """
    if request.method == 'GET':
        return render_template('seller_inventory_add.html')

    sid = current_user.id
    
    try:
        pid = int(request.form['pid'])
        qty = int(request.form.get('quantity', '0'))
        price_raw = request.form.get('price', '').strip()
        price = float(price_raw) if price_raw != '' else None
        
        Inventory.add_product(sid, pid, qty, price)
        flash('Product added to your inventory successfully!', 'success')
    except ValueError as e:
        flash(str(e), 'danger')
    except Exception as e:
        flash(f'Error adding product: {str(e)}', 'danger')
    
    return redirect(url_for('sellers.seller_inventory'))


@bp.route('/seller/inventory/update', methods=['POST'])
@seller_required
def update_inventory():
    """
    Update quantity and/or price for a product in seller's inventory.
    Atomic operation with authorization enforcement.
    """
    sid = current_user.id
    
    try:
        pid = int(request.form['pid'])
        qty_raw = request.form.get('quantity', '').strip()
        price_raw = request.form.get('price', '').strip()
        
        qty = int(qty_raw) if qty_raw != '' else None
        price = float(price_raw) if price_raw != '' else None
        
        Inventory.update_quantity(sid, pid, quantity=qty, price=price)
        flash('Inventory updated successfully!', 'success')
    except ValueError as e:
        flash(str(e), 'danger')
    except Exception as e:
        flash(f'Error updating inventory: {str(e)}', 'danger')
    
    return redirect(url_for('sellers.seller_inventory'))


@bp.route('/seller/inventory/remove', methods=['POST'])
@seller_required
def remove_inventory():
    """
    Remove a product from seller's inventory.
    Only allowed if no pending orders exist for this product.
    """
    sid = current_user.id
    
    try:
        pid = int(request.form['pid'])
        product = Product.get(pid)
        if product.main_sid == sid:
            raise ValueError("The creator of the product cannot remove their inventory.")
        Inventory.remove(sid, pid)
        flash('Product removed from your inventory.', 'success')
    except IntegrityError as e:
        if isinstance(getattr(e, "orig", None), ForeignKeyViolation):
            flash('Cannot remove this product because it is still in one or more carts. Ask the buyer to remove it or set the quantity to 0 instead.', 'warning')
        else:
            flash('Error removing product. Please try again.', 'danger')
    except ValueError as e:
        flash(str(e), 'danger')
    except Exception as e:
        flash(f'Error removing product: {str(e)}', 'danger')
    
    return redirect(url_for('sellers.seller_inventory'))

@bp.route('/seller/orders', methods=['GET'])
@seller_required
def seller_orders():
    """
    Display seller's order history.
    Shows only orders containing items this seller is responsible for.
    Supports search by buyer name/address.
    """
    from .models.order import Order
    
    sid = current_user.id
    q = request.args.get('q', '').strip()
    page = max(1, int(request.args.get('page', 1)))
    page_size = 20
    
    summaries = Order.seller_order_summaries(
        sid, 
        q=q, 
        limit=page_size, 
        offset=(page-1)*page_size
    )
    
    return render_template('seller_orders.html', 
                         summaries=summaries, 
                         q=q, 
                         page=page)


@bp.route('/seller/orders/fulfill', methods=['POST'])
@seller_required
def fulfill_line():
    """
    Mark a line item as fulfilled.
    Idempotent operation - safe to call multiple times.
    Does NOT modify inventory (stock deducted at order creation).
    """
    from .models.order import Order
    
    sid = current_user.id
    
    try:
        order_id = int(request.form['order_id'])
        line_no = int(request.form['line_no'])
        
        Order.fulfill_line(order_id, line_no, sid)
        flash('Line item marked as fulfilled.', 'success')
    except PermissionError as e:
        flash(str(e), 'danger')
    except ValueError as e:
        flash(str(e), 'warning')
    except Exception as e:
        flash(f'Error fulfilling item: {str(e)}', 'danger')
    
    return redirect(url_for('sellers.seller_orders'))


@bp.route('/seller/orders/cancel', methods=['POST'])
@seller_required
def cancel_line():
    """
    Cancel a line item and restore inventory.
    Only allowed for pending items.
    Implements the seller cancellation requirement.
    """
    from .models.order import Order
    
    sid = current_user.id
    
    try:
        order_id = int(request.form['order_id'])
        line_no = int(request.form['line_no'])
        
        Order.cancel_line(order_id, line_no, sid)
        flash('Line item cancelled and inventory restored.', 'success')
    except PermissionError as e:
        flash(str(e), 'danger')
    except ValueError as e:
        flash(str(e), 'warning')
    except Exception as e:
        flash(f'Error cancelling item: {str(e)}', 'danger')
    
    return redirect(url_for('sellers.seller_orders'))


@bp.route('/seller/products/search')
@seller_required
def seller_products_search():
    """
    Lightweight product search for the add-to-inventory dropdown.
    Limits results to reduce payload and excludes items already in inventory.
    """
    sid = current_user.id
    q = request.args.get('q', '').strip()
    limit = request.args.get('limit', 20)
    # Include all products so newly created items are discoverable immediately.
    # Inventory.add_product will still prevent duplicates server-side.
    results = Product.search_available_basic(q, limit=limit)
    return jsonify(results)
