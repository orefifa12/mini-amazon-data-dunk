from flask import current_app as app, jsonify

class Carts:
    def __init__(self, uid, pid, quantity, currently_available):
        self.uid = uid
        self.pid = pid
        self.quantity = quantity
        self.currently_available = currently_available

    @staticmethod
    def get_user_cart(id):
        """
        Retrieve all products in user's cart with product info
        """
        rows = app.db.execute(
            """
            SELECT Carts.iid, Products.name, Inventory.price, Carts.quantity AS quantity, Inventory.quantity AS currently_available
            FROM Carts
            JOIN Inventory ON Carts.iid = Inventory.id
            JOIN Products ON Products.id = Inventory.pid
            WHERE Carts.uid = :id
            """,
            id=id
        )
        cart_list = []
        for row in rows:
            if len(row) == 5:
                cart_list.append({
                    'iid': row[0],
                    'name': row[1],
                    'price': row[2],
                    'quantity': row[3],
                    'available': row[4]
                })

        return cart_list

    @staticmethod
    def update_quantity(uid, iid, new_quantity):
        """
        Update the quantity of an item in the cart.
        If new_quantity is 0 or less, removes the item.
        """
        if new_quantity <= 0:
            # Remove item if quantity is 0 or less
            app.db.execute(
                """
                DELETE FROM Carts
                WHERE uid = :uid AND iid = :iid
                """,
                uid=uid,
                iid=iid
            )
        else:
            # Update quantity
            app.db.execute(
                """
                UPDATE Carts
                SET quantity = :quantity
                WHERE uid = :uid AND iid = :iid
                """,
                uid=uid,
                iid=iid,
                quantity=new_quantity
            )

    @staticmethod
    def remove_item(uid, iid):
        """
        Remove an item from the cart
        """
        app.db.execute(
            """
            DELETE FROM Carts
            WHERE uid = :uid AND iid = :iid
            """,
            uid=uid,
            iid=iid
        )

