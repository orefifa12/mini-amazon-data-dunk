from flask import Blueprint, render_template, request
from .models.inventory import Inventory

bp = Blueprint('sellers', __name__)


@bp.route('/seller/inventory', methods=['GET', 'POST'])
def seller_inventory():
    sid = None
    products = None
    error = None

    if request.method == 'POST':
        sid_str = request.form.get('sid', '').strip()
    else:
        sid_str = request.args.get('sid', '').strip() if request.args.get('sid') else ''

    if sid_str:
        try:
            sid = int(sid_str)
            products = Inventory.products_for_seller(sid)
        except ValueError:
            error = 'Seller id must be an integer.'
        except Exception as e:
            error = str(e)

    return render_template('seller_inventory.html', sid=sid_str, products=products, error=error)
