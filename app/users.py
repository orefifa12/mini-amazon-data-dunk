from flask import render_template, redirect, url_for, flash, request, jsonify
from urllib.parse import urlparse
from flask_login import login_user, logout_user, current_user, login_required
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField
from wtforms.validators import ValidationError, DataRequired, Email, EqualTo
import datetime
from .models.purchase import Purchase

from .models.user import User


from flask import Blueprint
bp = Blueprint('users', __name__)


class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember_me = BooleanField('Remember Me')
    submit = SubmitField('Sign In')

def _purchase_to_dict(p):
    if hasattr(p, "to_dict"):
        d = p.to_dict()
    else:
        d = {k: v for k, v in p.__dict__.items() if not k.startswith("_")}
    if "time_purchased" in d and hasattr(d["time_purchased"], "isoformat"):
        d["time_purchased"] = d["time_purchased"].isoformat()
    return d


@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index.index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.get_by_auth(form.email.data, form.password.data)
        if user is None:
            flash('Invalid email or password')
            return redirect(url_for('users.login'))
        login_user(user)
        next_page = request.args.get('next')
        if not next_page or urlparse(next_page).netloc != '':
            next_page = url_for('index.index')

        return redirect(next_page)
    return render_template('login.html', title='Sign In', form=form)


class RegistrationForm(FlaskForm):
    firstname = StringField('First Name', validators=[DataRequired()])
    lastname = StringField('Last Name', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    password2 = PasswordField(
        'Repeat Password', validators=[DataRequired(),
                                       EqualTo('password')])
    submit = SubmitField('Register')

    def validate_email(self, email):
        if User.email_exists(email.data):
            raise ValidationError('Already a user with this email.')


@bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index.index'))
    form = RegistrationForm()
    if form.validate_on_submit():
        if User.register(form.email.data,
                         form.password.data,
                         form.firstname.data,
                         form.lastname.data):
            flash('Congratulations, you are now a registered user!')
            return redirect(url_for('users.login'))
    return render_template('register.html', title='Register', form=form)

@bp.route('/<int:uid>/purchases', methods=['GET'])
@login_required
def purchases(uid):
    if current_user.id != uid:
        return jsonify({'error': 'forbidden'}), 403
    since = datetime.datetime(1980, 9, 14, 0, 0, 0)
    result = Purchase.get_all_by_uid_since(uid, since)
    try:
        items = [_purchase_to_dict(p) for p in result]
    except TypeError:
        items = [_purchase_to_dict(result)]
    return jsonify({'user_id': uid, 'purchases': items})

@bp.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('index.index'))


@bp.route('/become-seller', methods=['POST'])
@login_required
def become_seller():
    """
    Allow a logged-in user to mark themselves as a seller.
    Updates the Users.is_seller flag and refreshes the session user.
    """
    # Update flag in DB
    app.db.execute(
        """
        UPDATE Users
        SET is_seller = TRUE
        WHERE id = :uid
        """,
        uid=current_user.id,
    )
    # Refresh current_user state
    refreshed = User.get(current_user.id)
    if refreshed:
        login_user(refreshed)
        flash('You are now marked as a seller.', 'success')
    else:
        flash('Could not update seller status.', 'danger')
    return redirect(url_for('index.index'))
