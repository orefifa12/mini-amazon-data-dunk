from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from .models.seller_feedback import SellerFeedback
from .models.user import User

bp = Blueprint('seller_feedback', __name__)

@login_required
@bp.route('/seller/<int:sid>/feedback', methods=['GET', 'POST'])
def submit_feedback(sid):
    """Submit or edit feedback for a seller."""
    # Prevent self-reviewing
    if current_user.id == sid:
        flash('You cannot review yourself.', 'error')
        return redirect(request.referrer or url_for('index.index'))
    
    # Get seller info
    seller = User.get(sid)
    if not seller:
        flash('Seller not found!', 'error')
        return redirect(url_for('index.index'))
    
    # Check if user has ordered from this seller
    if not SellerFeedback.has_ordered_from_seller(current_user.id, sid):
        flash('You must have ordered from this seller before you can leave a review.', 'error')
        return redirect(request.referrer or url_for('index.index'))
    
    # Get existing feedback if any
    user_feedback = SellerFeedback.get_by_uid_and_sid(current_user.id, sid)
    
    if request.method == 'POST':
        rating = request.form.get('rating')
        review_text = request.form.get('review_text', '')
        
        if not rating:
            flash('Please select a rating.', 'error')
            return render_template('seller_feedback_form.html',
                                 seller=seller,
                                 user_feedback=user_feedback)
        
        try:
            rating = int(rating)
            if rating < 1 or rating > 5:
                flash('Rating must be between 1 and 5.', 'error')
                return render_template('seller_feedback_form.html',
                                     seller=seller,
                                     user_feedback=user_feedback)
        except ValueError:
            flash('Invalid rating format.', 'error')
            return render_template('seller_feedback_form.html',
                                 seller=seller,
                                 user_feedback=user_feedback)
        
        # Add or update feedback
        SellerFeedback.add_or_update_feedback(current_user.id, sid, rating, review_text)
        flash('Review submitted successfully!', 'success')
        return redirect(url_for('seller_feedback.seller_profile', sid=sid))
    
    # GET request - show the form
    return render_template('seller_feedback_form.html',
                         seller=seller,
                         user_feedback=user_feedback)

@login_required
@bp.route('/seller/<int:sid>/feedback/delete', methods=['POST'])
def delete_feedback(sid):
    """Delete feedback for a seller."""
    SellerFeedback.delete_feedback(current_user.id, sid)
    flash('Review deleted successfully!', 'success')
    return redirect(url_for('seller_feedback.seller_profile', sid=sid))

@bp.route('/seller/<int:sid>', methods=['GET'])
def seller_profile(sid):
    """Public view of a seller with their reviews."""
    seller = User.get(sid)
    if not seller:
        flash('Seller not found!', 'error')
        return redirect(url_for('index.index'))
    
    # Get sort parameter for reviews
    from flask import request
    review_sort = request.args.get("review_sort", default="date", type=str)
    if review_sort not in ['date', 'rating', 'rating_asc', 'date_asc']:
        review_sort = 'date'

    # Pagination params
    page = request.args.get("page", default=1, type=int)
    page = max(1, page)
    per_page = 10
    
    # Get rating summary
    rating_summary = SellerFeedback.get_rating_summary(sid)
    
    # Get paginated reviews for this seller with sorting
    reviews, total_reviews = SellerFeedback.get_all_by_sid_paginated(
        sid, sort_by=review_sort, page=page, per_page=per_page
    )
    total_pages = (total_reviews + per_page - 1) // per_page
    
    # Check if current user can review (has ordered and hasn't reviewed yet)
    can_review = False
    user_feedback = None
    if current_user.is_authenticated:
        if SellerFeedback.has_ordered_from_seller(current_user.id, sid):
            user_feedback = SellerFeedback.get_by_uid_and_sid(current_user.id, sid)
            can_review = True
    
    return render_template('seller_profile.html',
                         seller=seller,
                         reviews=reviews,
                         can_review=can_review,
                         user_feedback=user_feedback,
                         rating_summary=rating_summary,
                         review_sort=review_sort,
                         page=page,
                         total_pages=total_pages,
                         total_reviews=total_reviews,
                         per_page=per_page)

