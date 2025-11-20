from flask import current_app as app, jsonify

class Product:
    def __init__(self, id, name, price, available, category_name):
        self.id = id
        self.name = name
        self.price = price
        self.available = available
        self.category_name = category_name

    @staticmethod
    def get(id):
        """
        Retrieve a single product by Product ID.
        """
        rows = app.db.execute(
            """
            SELECT Products.id, Products.name AS name, price, available, Categories.name as category_name
            FROM Products
            JOIN Categories ON Products.cid = Categories.id
            WHERE Products.id = :id
            """,
            id=id
        )

        return Product(*rows[0]) if rows else None

    @staticmethod
    def get_all(available=True):
        """
        Retrieve all products, filtered by availability.
        """
        rows = app.db.execute(
            """
            SELECT Products.id, Products.name AS name, price, available, Categories.name as category_name
            FROM Products
            JOIN Categories ON Products.cid = Categories.id
            WHERE available = :available
            """,
            available=available
        )

        return [Product(*row) for row in rows]
    
    @staticmethod
    def search(search):
        """
        Get products based on search input
        """
        formatted_search = f"%{search}%"
        rows = app.db.execute(
            """
            SELECT Products.id, Products.name AS name, price, available, Categories.name as category_name
            FROM Products
            JOIN Categories ON Products.cid = Categories.id
            WHERE Products.name LIKE :search
            """,
            search=formatted_search
        )
        return [Product(*row) for row in rows]
    
    @staticmethod
    def get_highest_k(k):
        """
        Get the inputted # of higheest cost products.
        """
        rows = app.db.execute(
            """
            SELECT Products.id, Products.name AS name, price, available, Categories.name as category_name
            FROM Products
            JOIN Categories ON Products.cid = Categories.id
            WHERE True
            ORDER BY Price DESC
            LIMIT :k
            """,
            k=k
        )
        # Update to allow for jsonifying files
        res = [
            {"id": r[0], "name": r[1], "price": r[2], "available": r[3], "category_name": r[4]}
            for r in rows
        ]
        return res

    @staticmethod
    def get_one_products_feedback(pid):
        """
        Get all feedback for a product.
        """
        rows = app.db.execute(
            """
            SELECT * FROM ProductFeedback WHERE pid = :pid
            """,
            pid=pid
        )

