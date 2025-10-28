from flask import jsonify, redirect, url_for, render_template
from flask_login import current_user
from humanize import naturaltime
from .models.wishlist import Wishlist
from .models.product import Product
from datetime import datetime

from flask import Blueprint
bp = Blueprint('wishlist', __name__)


def humanize_time(dt):
    return naturaltime(datetime.now()-dt)

@bp.route('/wishlist')
def wishlist():
    # get wishlist of user
    if current_user.is_authenticated:
        wishlist = Wishlist.get_by_user_id(current_user.id)
    else:
        wishlist = None
    # render the page by adding information to the index.html file
    if wishlist is not None:
        return render_template(
            'wishlist.html',
            wishlist=wishlist,
            humanize_time=humanize_time
        )
    else:
        return jsonify({}), 404

@bp.route('/wishlist/add/<int:product_id>', methods=['GET', 'POST'])
def wishlist_add(product_id):
    product = Product.get(product_id)
    
    if not current_user.is_authenticated:
        return redirect(url_for('users.login'))
    if product:
        Wishlist.add_wishlist_item(
            current_user.id,
            product_id,
            datetime.now()
        )
    return redirect(url_for('wishlist.wishlist'))