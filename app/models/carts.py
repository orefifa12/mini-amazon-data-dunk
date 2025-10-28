from flask import current_app as app, jsonify

class Carts:
    def __init__(self, uid, pid, quantity):
        self.uid = uid
        self.pid = pid
        self.quantity = quantity

    @staticmethod
    def get_user_cart(id):
        """
        Retrieve all products in user's cart
        """

        rows = app.db.execute(
            """
            SELECT *
            FROM Carts
            JOIN Products ON Carts.pid = Products.pid
            WHERE uid = :id
            """,
            id = id
        )

        return [Carts(*row) for row in rows] if rows else []