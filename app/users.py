from flask import render_template, redirect, url_for, flash, request, jsonify
from flask import current_app as app
from urllib.parse import urlparse
from flask_login import login_user, logout_user, current_user, login_required
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField, DecimalField, IntegerField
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
    address = StringField('Address', validators = [DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    password2 = PasswordField(
        'Repeat Password', validators=[DataRequired(),
                                       EqualTo('password')])
    submit = SubmitField('Register')

    def validate_email(self, email):
        if User.email_exists(email.data):
            raise ValidationError('Already a user with this email.')

class AccountForm(FlaskForm):
    firstname = StringField('First Name', validators=[DataRequired()])
    lastname  = StringField('Last Name', validators=[DataRequired()])
    email     = StringField('Email', validators=[DataRequired(), Email()])
    address   = StringField('Address')    
    new_password  = PasswordField('New Password')  
    new_password2 = PasswordField(
        'Repeat New Password',
        validators=[EqualTo('new_password', message='Passwords must match')]
    )
    submit = SubmitField('Update')

@bp.route('/account', methods=['GET', 'POST'])
@login_required
def account():
    return render_template('account.html', active_tab='overview')

@bp.route('/account/update_info', methods=['GET', 'POST'])
@login_required
def update_info():
    form = AccountForm()
    if request.method == 'GET':
        form.firstname.data = current_user.firstname
        form.lastname.data  = current_user.lastname
        form.email.data     = current_user.email
        if hasattr(current_user, 'address'):
            form.address.data = current_user.address or ''

    if form.validate_on_submit():
        if User.email_already_taken(form.email.data, current_user.id):
            form.email.errors.append('That email address is already in use.')
        else:
            new_pw = form.new_password.data.strip() if form.new_password.data else None


            updated = User.update_profile(
                current_user.id,
                form.email.data,
                form.firstname.data,
                form.lastname.data,
                form.address.data,
                new_password=new_pw
            )

            flash('Account updated successfully.')
            return redirect(url_for('users.account'))

    return render_template('account_update_info.html', title='Update Account Info', active_tab =  "update_info", form=form)

class DepositForm(FlaskForm):
    amount = DecimalField('Amount', validators = [DataRequired()])
    bank_account = IntegerField('Bank Account Number', validators = [DataRequired()])
    routing_num = IntegerField('Routing Number', validators = [DataRequired()])
    submit = SubmitField('Deposit')

class WithdrawForm(FlaskForm):
    amount = DecimalField('Amount', validators = [DataRequired()])
    bank_account = IntegerField('Bank Account Number', validators = [DataRequired()])
    routing_num = IntegerField('Routing Number', validators = [DataRequired()])
    submit = SubmitField('Withdraw')

@bp.route('/account/balance', methods=['GET', 'POST'])
@login_required
def account_balance():
    depositform = DepositForm(prefix = 'deposit')
    withdrawform = WithdrawForm(prefix = 'withdraw')
    
    if depositform.submit.data and depositform.validate_on_submit():
        print("DEBUG: hit deposit branch")
        amount = depositform.amount.data
        updated = User.update_balance(current_user.id, amount)
        flash(f"Successfully deposited ${amount:.2f}.")
        return redirect(url_for('users.account_balance'))

    if withdrawform.submit.data and withdrawform.validate_on_submit():
        print("DEBUG: hit withdraw branch")
        amount = withdrawform.amount.data
        if amount > current_user.balance:
            flash("Withdrawal Failed: You cannot withdraw more than your current balance")
        else:
            updated = User.update_balance(current_user.id, -amount)
            flash(f"Successfully withdrew ${amount:.2f}.")
            return redirect(url_for('users.account_balance'))
    return render_template('account_balance.html', balance = current_user.balance, active_tab = 'balance', depositform = depositform, withdrawform = withdrawform)



@bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index.index'))
    form = RegistrationForm()
    if form.validate_on_submit():
        if User.register(form.email.data,
                         form.password.data,
                         form.firstname.data,
                         form.lastname.data,
                         form.address.data):
            flash('Congratulations, you are now a registered user!')
            return redirect(url_for('users.login'))
    return render_template('register.html', title='Register', form=form)



@bp.route('/account/purchase_history')
@login_required
def purchase_history():
    rows = app.db.execute(
        """
        SELECT
            oi.order_id AS id,               
            p.name       AS product_name,  
            oi.quantity  AS quantity,  
            o.created_at AS time_purchased,   
            o.status     AS shipping_status,  
            oi.fulfilled_at AS delivery_date                  
        FROM Orders o
        JOIN OrderItems oi ON o.id = oi.order_id
        JOIN Products p    ON oi.product_id = p.id
        WHERE o.buyer_id = :uid
        ORDER BY o.created_at DESC, oi.order_id DESC, oi.line_no
        """,
        uid = current_user.id
    )
    return render_template('purchase_history.html', purchase_history = rows, active_tab = 'purchase_history')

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
