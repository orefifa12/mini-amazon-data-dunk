from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from .models.inventory import Inventory
from .models.product import Product

bp = Blueprint('sellers', __name__)


@bp.route('/seller/inventory', methods=['GET', 'POST'])
@login_required
def seller_inventory():
    """Manage current user's inventory: list, add, update, remove."""
    sid = current_user.id

    if request.method == 'POST':
        action = request.form.get('action')
        try:
            if action == 'add':
                pid = int(request.form['pid'])
                qty = int(request.form.get('quantity', '0'))
                Inventory.add_product(sid, pid, qty)
                flash('Product added/updated in inventory.', 'success')
            elif action == 'update':
                pid = int(request.form['pid'])
                qty = int(request.form.get('quantity', '0'))
                Inventory.update_quantity(sid, pid, qty)
                flash('Quantity updated.', 'success')
            elif action == 'remove':
                pid = int(request.form['pid'])
                Inventory.remove(sid, pid)
                flash('Product removed from inventory.', 'success')
        except Exception as e:
            flash(str(e), 'danger')
        return redirect(url_for('sellers.seller_inventory'))

    rows = Inventory.list_with_quantity(sid)
    products = [
        {
            'id': r[0], 'name': r[1], 'price': r[2], 'available': r[3], 'quantity': r[4]
        } for r in rows
    ]
    # products that can be added (available and not already in inventory)
    existing_pids = set([p['id'] for p in products])
    addable = [p for p in Product.get_all(True) if p.id not in existing_pids]
    return render_template('seller_inventory.html', products=products, addable=addable)


@bp.route('/seller/orders', methods=['GET'])
@login_required
def seller_orders():
    from .models.order import Order
    sid = current_user.id
    q = request.args.get('q', '').strip()
    page = max(1, int(request.args.get('page', 1)))
    page_size = 20
    summaries = Order.seller_order_summaries(sid, q=q, limit=page_size, offset=(page-1)*page_size)
    return render_template('seller_orders.html', summaries=summaries, q=q, page=page)


@bp.route('/seller/orders/fulfill', methods=['POST'])
@login_required
def fulfill_line():
    from .models.order import Order
    sid = current_user.id
    order_id = int(request.form['order_id'])
    line_no = int(request.form['line_no'])
    try:
        Order.fulfill_line(order_id, line_no, sid)
        flash('Line item marked as fulfilled.', 'success')
    except Exception as e:
        flash(str(e), 'danger')
    return redirect(url_for('sellers.seller_orders'))
