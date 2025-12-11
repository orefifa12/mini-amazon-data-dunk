from flask import render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from .models.product_feedback import ProductFeedback
from .models.purchase import Purchase
from .models.user import User

from flask import Blueprint
bp = Blueprint('product_feedback', __name__)


@bp.route('/social-guru')
def all_reviews_search():
    """Social Guru: Search form to find user feedback"""
    return render_template('all_reviews_search.html')


@bp.route('/social-guru/<int:uid>')
def all_reviews(uid):
    """Show all reviews (product and seller) by a user with pagination"""
    # Get user info
    user = User.get(uid)
    if not user:
        flash('User not found!', 'error')
        return redirect(url_for('product_feedback.all_reviews_search'))
    
    # Get all product feedback
    product_feedback = ProductFeedback.get_all_feedback_with_product_info(uid)
    
    # Get all seller feedback
    from .models.seller_feedback import SellerFeedback
    seller_feedback = SellerFeedback.get_all_feedback_with_seller_info(uid)
    
    # Combine and sort by time_submitted (reverse chronological)
    all_feedback = []
    
    # Add product reviews with type indicator
    for pf in product_feedback:
        all_feedback.append({
            'type': 'product',
            'id': pf['pid'],
            'name': pf['product_name'],
            'rating': pf['rating'],
            'review_text': pf['review_text'],
            'time_submitted': pf['time_submitted'],
            'price': pf.get('product_price'),
        })
    
    # Add seller reviews with type indicator
    for sf in seller_feedback:
        all_feedback.append({
            'type': 'seller',
            'id': sf['sid'],
            'name': f"{sf['seller_firstname']} {sf['seller_lastname']}",
            'rating': sf['rating'],
            'review_text': sf['review_text'],
            'time_submitted': sf['time_submitted'],
        })
    
    # Sort by time_submitted in reverse chronological order
    all_feedback.sort(key=lambda x: x['time_submitted'], reverse=True)
    
    # Pagination: 10 reviews per page
    page = request.args.get('page', default=1, type=int)
    page = max(1, page)  # Ensure page is at least 1
    per_page = 10
    total_reviews = len(all_feedback)
    total_pages = (total_reviews + per_page - 1) // per_page  # Ceiling division
    
    # Calculate slice indices
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    
    # Get paginated feedback
    paginated_feedback = all_feedback[start_idx:end_idx]
    
    return render_template('all_reviews.html',
                         user=user,
                         feedback_data=paginated_feedback,
                         page=page,
                         total_pages=total_pages,
                         total_reviews=total_reviews,
                         has_next=page < total_pages,
                         has_prev=page > 1)


@bp.route('/social-guru/search', methods=['POST'])
def search_user_feedback():
    """Handle user search form submission (by name or ID)"""
    search_query = request.form.get('search_query', '').strip()
    search_type = request.form.get('search_type', 'name')  # 'name' or 'id'
    
    if not search_query:
        flash('Please enter a search query!', 'error')
        return redirect(url_for('product_feedback.all_reviews_search'))
    
    if search_type == 'id':
        # Search by user ID
        try:
            uid = int(search_query)
            user = User.get(uid)
            if user:
                return redirect(url_for('product_feedback.all_reviews', uid=uid))
            else:
                flash('User not found!', 'error')
                return redirect(url_for('product_feedback.all_reviews_search'))
        except ValueError:
            flash('Please enter a valid user ID (number)!', 'error')
            return redirect(url_for('product_feedback.all_reviews_search'))
    else:
        # Search by name
        users = User.search_by_name(search_query, limit=50)
        
        if not users:
            flash(f'No users found matching "{search_query}"', 'error')
            return redirect(url_for('product_feedback.all_reviews_search'))
        elif len(users) == 1:
            # Single match - redirect directly to their reviews
            return redirect(url_for('product_feedback.all_reviews', uid=users[0].id))
        else:
            # Multiple matches - show selection page
            return render_template('all_reviews_search_results.html',
                                 users=users,
                                 search_query=search_query)

@login_required
@bp.route('/product/<int:pid>/feedback', methods=['GET', 'POST'])
def submit_feedback(pid):
    from .models.product import Product
    
    # Get product info
    product = Product.get(pid)
    if not product:
        flash('Product not found!', 'error')
        return redirect(url_for('index.index'))

    # Check if user has purchased this product
    has_purchased = Purchase.has_purchased_product(current_user.id, pid)

    # Get existing feedback if any
    user_feedback = ProductFeedback.get_by_uid_and_pid(current_user.id, pid)

    # User can review if they've purchased OR if they have existing feedback (edge case: purchase records deleted)
    # Priority: If purchased, always allow review (even after deletion)
    can_review = has_purchased or (user_feedback and len(user_feedback) > 0)

    
    if request.method == 'POST':
        rating = request.form.get('rating')
        review_text = request.form.get('review_text', '')
        
        if not rating:
            flash('Please select a rating.', 'error')
            return render_template('product_feedback_form.html',
                                   product=product,
                                   user_feedback=user_feedback,
                                   has_purchased=has_purchased,
                                   can_review=can_review)
        
        try:
            is_new_submission = not (user_feedback and len(user_feedback) > 0)
            if is_new_submission and not has_purchased:
                flash('You must purchase this product before you can submit a review.', 'error')
                return render_template('product_feedback_form.html',
                                       product=product,
                                       user_feedback=user_feedback,
                                       has_purchased=has_purchased,
                                       can_review=can_review)

            rating = int(rating)
            if rating < 1 or rating > 5:
                flash('Rating must be between 1 and 5.', 'error')
                return render_template('product_feedback_form.html',
                                       product=product,
                                       user_feedback=user_feedback,
                                       has_purchased=has_purchased,
                                       can_review=can_review)
        except ValueError:
            flash('Invalid rating format.', 'error')
            return render_template('product_feedback_form.html',
                                   product=product,
                                   user_feedback=user_feedback,
                                   has_purchased=has_purchased,
                                   can_review=can_review)
        
        # Add or update feedback - note the correct parameter order: uid, pid, rating, review_text
        ProductFeedback.add_or_update_feedback(current_user.id, pid, rating, review_text)
        flash('Review submitted successfully!', 'success')
        return redirect(url_for('product.product_page', product_id=pid))
    
    # GET request - show the form
    return render_template('product_feedback_form.html',
                           product=product,
                           user_feedback=user_feedback,
                           has_purchased=has_purchased,
                           can_review=can_review)

@login_required
@bp.route('/product/<int:pid>/feedback/delete', methods=['POST'])
def delete_feedback(pid):
    ProductFeedback.delete_feedback(current_user.id, pid)
    return redirect(url_for('product.product_page', product_id=pid))

@login_required
@bp.route('/my-feedback')
def my_feedback():
    """Show all feedback submitted by the current user (both product and seller reviews)"""
    if not current_user.is_authenticated:
        flash('Please log in to view your feedback.', 'warning')
        return redirect(url_for('users.login'))
    
    # Get product feedback
    product_feedback = ProductFeedback.get_all_feedback_with_product_info(current_user.id)
    
    # Get seller feedback
    from .models.seller_feedback import SellerFeedback
    seller_feedback = SellerFeedback.get_all_feedback_with_seller_info(current_user.id)
    
    # Combine and sort by time_submitted (reverse chronological)
    all_feedback = []
    
    # Add product reviews with type indicator
    for pf in product_feedback:
        all_feedback.append({
            'type': 'product',
            'id': pf['pid'],
            'name': pf['product_name'],
            'rating': pf['rating'],
            'review_text': pf['review_text'],
            'time_submitted': pf['time_submitted'],
            'price': pf.get('product_price'),
        })
    
    # Add seller reviews with type indicator
    for sf in seller_feedback:
        all_feedback.append({
            'type': 'seller',
            'id': sf['sid'],
            'name': f"{sf['seller_firstname']} {sf['seller_lastname']}",
            'rating': sf['rating'],
            'review_text': sf['review_text'],
            'time_submitted': sf['time_submitted'],
        })
    
    # Sort by time_submitted in reverse chronological order
    all_feedback.sort(key=lambda x: x['time_submitted'], reverse=True)
    
    return render_template('my_feedback.html', active_tab = "my_feedback",
                         feedback_data=all_feedback)