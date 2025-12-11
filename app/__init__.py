from flask import Flask
from flask_login import LoginManager
from .config import Config
from .db import DB


login = LoginManager()
login.login_view = 'users.login'

def create_app():
    app = Flask(__name__, static_folder='static')
    app.config.from_object(Config)

    app.db = DB(app)
    login.init_app(app)

    from .index import bp as index_bp
    app.register_blueprint(index_bp)

    from .users import bp as user_bp
    app.register_blueprint(user_bp)

    from .sellers import bp as sellers_bp
    app.register_blueprint(sellers_bp)

    from .carts import bp as carts_bp
    app.register_blueprint(carts_bp)

    from .wishlist import bp as wishlist_bp
    app.register_blueprint(wishlist_bp)

    from .product import bp as product_bp
    app.register_blueprint(product_bp)

    from .product_feedback import bp as product_feedback_bp
    app.register_blueprint(product_feedback_bp)

    from .seller_feedback import bp as seller_feedback_bp
    app.register_blueprint(seller_feedback_bp)

    # global var of categories for base's category search.
    @app.context_processor
    def inject_categories():
        from .product import Product
        return dict(categories=Product.list_categories())

    return app
