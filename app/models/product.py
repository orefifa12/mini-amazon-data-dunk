from flask import current_app as app, jsonify

# Generic query to get a product's data, category, images, and main seller's inventory  
class Product:
    def __init__(self, id, name, price, quantity, category_name, image_links, review_count, review_score):
        self.id = id
        self.name = name
        self.price = price
        self.quantity = quantity
        self.category_name = category_name
        self.image_links = image_links or []
        self.review_count = review_count
        self.review_score = review_score

    @staticmethod
    def _add_images(rows):
        result = []
        for row in rows:
            pid = row[0]
            image_rows = app.db.execute(
                "SELECT image_link FROM ProductImages WHERE pid = :pid ORDER BY order_index",
                pid=pid
            )
            image_links = [r[0] for r in image_rows]
            result.append(Product(*row, image_links))
        return result

    @staticmethod
    def get(id):
        """
        Retrieve a single product by Product ID.
        """
        rows = app.db.execute(
            """
                SELECT Products.id, Products.name AS name, Inventory.price AS price, quantity, Categories.name as category_name, review_count, review_score
                FROM Products
                JOIN Categories ON Products.cid = Categories.id
                LEFT JOIN Inventory ON Products.main_sid = Inventory.sid AND Products.id = Inventory.pid
                WHERE Products.id = :id 
            """,
            id=id
        )

        result = Product._add_images(rows)
        return result[0] if result else None

    @staticmethod
    def get_all(available=True):
        """
        Retrieve all products, filtered by availability.
        """
        rows = app.db.execute(
            """
                SELECT Products.id, Products.name AS name, Inventory.price AS price, quantity, Categories.name as category_name, review_count, review_score
                FROM Products
                JOIN Categories ON Products.cid = Categories.id
                LEFT JOIN Inventory ON Products.main_sid = Inventory.sid AND Products.id = Inventory.pid
                WHERE quantity > 0
            """,
            available=available
        )

        return Product._add_images(rows)
    
    @staticmethod
    def search(search):
        """
        Get products based on search input
        """
        formatted_search = f"%{search}%"
        rows = app.db.execute(
            """
                SELECT Products.id, Products.name AS name, Inventory.price AS price, quantity, Categories.name as category_name, review_count, review_score
                FROM Products
                JOIN Categories ON Products.cid = Categories.id
                LEFT JOIN Inventory ON Products.main_sid = Inventory.sid AND Products.id = Inventory.pid
                WHERE Products.name LIKE :search
            """,
            search=formatted_search
        )
        return Product._add_images(rows)
    
    @staticmethod
    def get_highest_k(k):
        """
        Get the inputted # of higheest cost products.
        """
        rows = app.db.execute(
            """
                SELECT Products.id, Products.name AS name, Inventory.price AS price, quantity, Categories.name as category_name, review_count, review_score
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

