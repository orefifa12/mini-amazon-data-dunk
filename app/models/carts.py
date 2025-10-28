from flask import current_app as app, jsonify

class Carts:
    def __init__(self, uid, pid, quantity):
        self.uid = uid
        self.pid = pid
        self.quantity = quantity

    @staticmethod
    def get_user_cart(id):
        """
        Retrieve all products in user's cart with product info
        """
        rows = app.db.execute(
            """
            SELECT Products.name, Products.price, Carts.quantity, Products.available
            FROM Carts
            JOIN Products ON Carts.pid = Products.id
            WHERE Carts.uid = :id
            """,
            id=id
        )
        cart_list = []
        for row in rows:
            if len(row) == 4:
                cart_list.append({
                    'name': row[0],
                    'price': row[1],
                    'quantity': row[2],
                    'available': row[3]
                })

        return cart_list

