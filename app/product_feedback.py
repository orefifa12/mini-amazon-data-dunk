from flask import render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from .models.product_feedback import ProductFeedback
from .models.user import User

from flask import Blueprint
bp = Blueprint('product_feedback', __name__)


@bp.route('/social-guru')
def all_reviews_search():
    """Social Guru: Search form to find user feedback"""
    return render_template('all_reviews_search.html')


@bp.route('/social-guru/<int:uid>')
def all_reviews(uid):
    """Social Guru: Show the 5 most recent feedback posts by a user"""
    # Get user info
    user = User.get(uid)
    if not user:
        flash('User not found!', 'error')
        return redirect(url_for('product_feedback.all_reviews_search'))
    
    # Get recent feedback with product info
    feedback_data = ProductFeedback.get_feedback_with_product_info(uid, limit=5)
    
    return render_template('all_reviews.html',
                         user=user,
                         feedback_data=feedback_data)


@bp.route('/social-guru/search', methods=['POST'])
def search_user_feedback():
    """Handle user ID search form submission"""
    user_id = request.form.get('user_id')
    if not user_id:
        flash('Please enter a user ID!', 'error')
        return redirect(url_for('product_feedback.all_reviews_search'))
    
    try:
        uid = int(user_id)
        return redirect(url_for('product_feedback.all_reviews', uid=uid))
    except ValueError:
        flash('Please enter a valid user ID (number)!', 'error')
        return redirect(url_for('product_feedback.all_reviews_search'))

@login_required
@bp.route('/product/<int:pid>/feedback', methods=['GET', 'POST'])
def submit_feedback(pid):
    from .models.product import Product
    
    # Get product info
    product = Product.get(pid)
    if not product:
        flash('Product not found!', 'error')
        return redirect(url_for('index.index'))
    
    # Check if user has purchased the product
    has_purchased = ProductFeedback.has_user_purchased_product(current_user.id, pid)
    
    # Get existing feedback if any
    user_feedback = ProductFeedback.get_by_uid_and_pid(current_user.id, pid)
    
    # If user has existing feedback, allow edit/delete even if they haven't purchased
    # (they may have purchased before but the purchase record was removed, or they're editing an old review)
    if not has_purchased and not (user_feedback and len(user_feedback) > 0):
        flash('You must purchase this product before you can submit a review.', 'error')
        return redirect(url_for('product.product_page', product_id=pid))
    
    if request.method == 'POST':
        # Double-check purchase status on POST (security measure)
        if not has_purchased and not (user_feedback and len(user_feedback) > 0):
            flash('You must purchase this product before you can submit a review.', 'error')
            return redirect(url_for('product.product_page', product_id=pid))
        
        rating = request.form.get('rating')
        review_text = request.form.get('review_text', '')
        
        if not rating:
            flash('Please select a rating.', 'error')
            return render_template('product_feedback_form.html',
                                 product=product,
                                 user_feedback=user_feedback,
                                 has_purchased=has_purchased)
        
        try:
            rating = int(rating)
            if rating < 1 or rating > 5:
                flash('Rating must be between 1 and 5.', 'error')
                return render_template('product_feedback_form.html',
                                     product=product,
                                     user_feedback=user_feedback,
                                     has_purchased=has_purchased)
        except ValueError:
            flash('Invalid rating format.', 'error')
            return render_template('product_feedback_form.html',
                                 product=product,
                                 user_feedback=user_feedback,
                                 has_purchased=has_purchased)
        
        # Add or update feedback - note the correct parameter order: uid, pid, rating, review_text
        ProductFeedback.add_or_update_feedback(current_user.id, pid, rating, review_text)
        flash('Review submitted successfully!', 'success')
        return redirect(url_for('product.product_page', product_id=pid))
    
    # GET request - show the form
    return render_template('product_feedback_form.html',
                         product=product,
                         user_feedback=user_feedback,
                         has_purchased=has_purchased)

@login_required
@bp.route('/product/<int:pid>/feedback/delete', methods=['POST'])
def delete_feedback(pid):
    ProductFeedback.delete_feedback(current_user.id, pid)
    return redirect(url_for('product.product_page', product_id=pid))

@login_required
@bp.route('/my-feedback')
def my_feedback():
    """Show all feedback submitted by the current user"""
    if not current_user.is_authenticated:
        flash('Please log in to view your feedback.', 'warning')
        return redirect(url_for('users.login'))
    
    feedback_data = ProductFeedback.get_all_feedback_with_product_info(current_user.id)
    
    return render_template('my_feedback.html',
                         feedback_data=feedback_data)