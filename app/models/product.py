from flask import current_app as app, jsonify

class Product:
    def __init__(self, id, name, price, quantity, category_name):
        self.id = id
        self.name = name
        self.price = price
        self.quantity = quantity
        self.category_name = category_name

    @staticmethod
    def get(id):
        """
        Retrieve a single product by Product ID.
        """
        rows = app.db.execute(
            """
            SELECT Products.id, Products.name AS name, Inventory.price AS price, quantity, Categories.name as category_name
            FROM Products
            JOIN Categories ON Products.cid = Categories.id
            LEFT JOIN Inventory ON Products.main_sid = Inventory.sid AND Products.id = Inventory.pid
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
            SELECT Products.id, Products.name AS name, Inventory.price AS price, quantity, Categories.name as category_name
            FROM Products
            JOIN Categories ON Products.cid = Categories.id
            LEFT JOIN Inventory ON Products.main_sid = Inventory.sid AND Products.id = Inventory.pid
            WHERE quantity > 0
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
            SELECT Products.id, Products.name AS name, Inventory.price AS price, quantity, Categories.name as category_name
            FROM Products
            JOIN Categories ON Products.cid = Categories.id
            LEFT JOIN Inventory ON Products.main_sid = Inventory.sid AND Products.id = Inventory.pid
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
            SELECT Products.id, Products.name AS name, Inventory.price AS price, quantity, Categories.name as category_name
            FROM Products
            JOIN Categories ON Products.cid = Categories.id
            LEFT JOIN Inventory ON Products.main_sid = Inventory.sid AND Products.id = Inventory.pid
            WHERE True
            ORDER BY price DESC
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

