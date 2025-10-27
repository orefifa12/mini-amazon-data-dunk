from flask import render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from .models.feedback import Feedback
from .models.user import User

from flask import Blueprint
bp = Blueprint('feedback', __name__)


@bp.route('/social-guru')
def social_guru_search():
    """Social Guru: Search form to find user feedback"""
    return render_template('social_guru_search.html')


@bp.route('/social-guru/<int:uid>')
def social_guru(uid):
    """Social Guru: Show the 5 most recent feedback posts by a user"""
    # Get user info
    user = User.get(uid)
    if not user:
        flash('User not found!', 'error')
        return redirect(url_for('feedback.social_guru_search'))
    
    # Get recent feedback with product info
    feedback_data = Feedback.get_feedback_with_product_info(uid, limit=5)
    
    return render_template('social_guru.html',
                         user=user,
                         feedback_data=feedback_data)


@bp.route('/social-guru/search', methods=['POST'])
def search_user_feedback():
    """Handle user ID search form submission"""
    user_id = request.form.get('user_id')
    if not user_id:
        flash('Please enter a user ID!', 'error')
        return redirect(url_for('feedback.social_guru_search'))
    
    try:
        uid = int(user_id)
        return redirect(url_for('feedback.social_guru', uid=uid))
    except ValueError:
        flash('Please enter a valid user ID (number)!', 'error')
        return redirect(url_for('feedback.social_guru_search'))
