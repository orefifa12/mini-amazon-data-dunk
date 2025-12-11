from flask_login import UserMixin
from flask import current_app as app
from werkzeug.security import generate_password_hash, check_password_hash

from .. import login


class User(UserMixin):
    def __init__(self, id, email, firstname, lastname, address=None, balance=0.0, is_seller=False):
        self.id = id
        self.email = email
        self.firstname = firstname
        self.lastname = lastname
        self.address = address
        self.balance = balance
        self.is_seller = is_seller

    @staticmethod
    def get_by_auth(email, password):
        rows = app.db.execute("""
SELECT password, id, email, firstname, lastname, address, balance, is_seller
FROM Users
WHERE email = :email
""",
                              email=email)
        if not rows:  # email not found
            return None
        elif not check_password_hash(rows[0][0], password):
            # incorrect password
            return None
        else:
            return User(*(rows[0][1:]))

    @staticmethod
    def email_exists(email):
        rows = app.db.execute("""
            SELECT email
            FROM Users
            WHERE email = :email
            """, email=email)
        return len(rows) > 0

    @staticmethod
    def register(email, password, firstname, lastname, address):
        try:
            rows = app.db.execute("""
                INSERT INTO Users(email, password, firstname, lastname, address, balance, is_seller)
                VALUES(:email, :password, :firstname, :lastname, :address, 0.0, FALSE)
                RETURNING id
            """,
            email=email,
            password=generate_password_hash(password),
            firstname=firstname,
            lastname=lastname,
            address=address)
            new_id = rows[0][0]
            return User.get(new_id)
        except Exception as e:
            print("REGISTER ERROR:", str(e))
            return None

    @staticmethod
    @login.user_loader
    def get(id):
        """Flask-Login user loader: given a user id, return the corresponding User."""
        rows = app.db.execute("""
            SELECT id, email, firstname, lastname, address, balance, is_seller
            FROM Users
            WHERE id = :id
        """, id=id)
        return User(*rows[0]) if rows else None

    @staticmethod   
    def email_already_taken(email, uid):
        rows = app.db.execute("""
        SELECT 1
        FROM Users
        WHERE email = :email AND id <> :uid
    """, email=email, uid=uid)
        return len(rows) > 0

    @staticmethod
    def update_profile(uid, email, firstname, lastname, address, new_password=None):
        if new_password:
            hashed_pw = generate_password_hash(new_password)
            rows = app.db.execute("""
                UPDATE Users
                SET email = :email,
                    password = :password,
                    firstname = :firstname,
                    lastname = :lastname,
                    address = :address
                WHERE id = :uid
                RETURNING id, email, firstname, lastname, address, balance
            """,
            uid=uid,
            email=email,
            password=hashed_pw,
            firstname=firstname,
            lastname=lastname,
            address=address)
        else:
            rows = app.db.execute("""
                UPDATE Users
                SET email = :email,
                    firstname = :firstname,
                    lastname = :lastname,
                    address = :address
                WHERE id = :uid
                RETURNING id, email, firstname, lastname, address, balance
            """,
            uid=uid,
            email=email,
            firstname=firstname,
            lastname=lastname,
            address=address)
        return User(*rows[0]) if rows else None

    @staticmethod
    def update_balance(uid, amount):
        rows = app.db.execute("""
                UPDATE Users
                SET balance = balance + :amount
                WHERE id = :uid
                RETURNING id, email, firstname, lastname, address, balance
            """,
            uid = uid,
            amount = amount)
        return User(*rows[0]) if rows else None

    @staticmethod
    def search_by_name(name_query, limit=20):
        """Search users by first name or last name (case-insensitive partial match)"""
        search_term = f"%{name_query}%"
        rows = app.db.execute("""
            SELECT id, email, firstname, lastname, address, balance, is_seller
            FROM Users
            WHERE firstname ILIKE :search OR lastname ILIKE :search 
               OR (firstname || ' ' || lastname) ILIKE :search
            ORDER BY firstname, lastname
            LIMIT :limit
        """,
        search=search_term,
        limit=limit)
        return [User(*row) for row in rows]