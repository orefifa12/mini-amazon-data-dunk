from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from functools import wraps
from .models.inventory import Inventory
from .models.product import Product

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
    
    # Get current inventory with quantities and prices
    rows = Inventory.list_with_quantity(sid)
    products = [
        {
            'id': r[0], 
            'name': r[1], 
            'base_price': r[2], 
            'available': r[3], 
            'quantity': r[4],
            'seller_price': r[5]  # seller-specific price
        } for r in rows
    ]
    
    # Get products that can be added (not already in inventory)
    existing_pids = set([p['id'] for p in products])
    all_products = Product.get_all(True)
    addable = [p for p in all_products if p.id not in existing_pids]
    
    return render_template('seller_inventory.html', 
                         products=products, 
                         addable=addable)


@bp.route('/seller/inventory/add', methods=['POST'])
@seller_required
def add_inventory():
    """
    Add a product to seller's inventory.
    Requires: product_id, quantity. Price optional (defaults to base price).
    Prevents duplicates and validates inputs.
    """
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
        Inventory.remove(sid, pid)
        flash('Product removed from your inventory.', 'success')
    except ValueError as e:
        flash(str(e), 'danger')
    except Exception as e:
        flash(f'Error removing product: {str(e)}', 'danger')
    
    return redirect(url_for('sellers.seller_inventory'))


@bp.route('/seller/products/create', methods=['GET', 'POST'])
@seller_required
def create_product():
    """
    Allow sellers to create new products.
    Validates name uniqueness and required fields.
    """
    categories = Product.list_categories()
    if request.method == 'POST':
        try:
            name = request.form.get('name', '').strip()
            # Description/images intentionally ignored per updated requirements
            description = None
            price = float(request.form.get('price', '0'))
            extra_images = []
            cid = int(request.form.get('cid'))
            
            product = Product.create(
                name=name,
                description=description,
                price=price,
                main_sid=current_user.id,
                image_urls=extra_images,
                cid=cid
            )
            
            flash(f'Product "{product.name}" created successfully!', 'success')
            return redirect(url_for('sellers.seller_inventory'))
        except ValueError as e:
            flash(str(e), 'danger')
        except Exception as e:
            flash(f'Error creating product: {str(e)}', 'danger')
    
    return render_template('create_product.html', categories=categories)


@bp.route('/seller/products/<int:product_id>/edit', methods=['GET', 'POST'])
@seller_required
def edit_product(product_id):
    """Edit an existing product (creator-only)."""
    product = Product.get(product_id)
    if not product:
        flash('Product not found', 'danger')
        return redirect(url_for('sellers.seller_inventory'))
    if (getattr(product, 'main_sid', None)) != current_user.id:
        flash('Only the creator can edit this product.', 'danger')
        return redirect(url_for('sellers.seller_inventory'))

    categories = Product.list_categories()

    if request.method == 'POST':
        try:
            name = request.form.get('name', '').strip()
            # Description/images intentionally ignored per updated requirements
            description = None
            price_raw = request.form.get('price', '').strip()
            extra_images = []
            cid = int(request.form.get('cid'))
            available = request.form.get('available') == 'on'

            Product.update(
                product_id,
                current_user.id,
                name=name,
                description=description,
                price=float(price_raw) if price_raw else None,
                image_urls=extra_images,
                available=available,
                cid=cid
            )
            flash('Product updated successfully.', 'success')
            return redirect(url_for('sellers.seller_inventory'))
        except ValueError as e:
            flash(str(e), 'danger')
        except PermissionError as e:
            flash(str(e), 'danger')
        except Exception as e:
            flash(f'Error updating product: {str(e)}', 'danger')

    return render_template('edit_product.html', product=product, categories=categories)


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
