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
            SELECT Carts.iid, Products.id, Products.name, Inventory.price, Carts.quantity AS quantity, Inventory.quantity AS currently_available, Inventory.sid
            FROM Carts
            JOIN Inventory ON Carts.iid = Inventory.id
            JOIN Products ON Products.id = Inventory.pid
            WHERE Carts.uid = :id
            """,
            id=id
        )
        cart_list = []
        for row in rows:
            if len(row) == 7:
                cart_list.append({
                    'iid': row[0],
                    'pid': row[1],
                    'name': row[2],
                    'price': row[3],
                    'quantity': row[4],
                    'available': row[5],
                    'sid': row[6]  # seller_id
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

    @staticmethod
    def add_to_cart(uid, iid, quantity=1):
        """
        Add an item to the cart or update quantity if it already exists.
        Returns True if successful, False if inventory is insufficient.
        """
        # First, check if inventory item exists and get available quantity
        inventory_rows = app.db.execute(
            """
            SELECT quantity FROM Inventory WHERE id = :iid
            """,
            iid=iid
        )
        
        if not inventory_rows:
            return False  # Inventory item doesn't exist
        
        available_quantity = inventory_rows[0][0]
        
        # Check if item already exists in cart
        existing_rows = app.db.execute(
            """
            SELECT quantity FROM Carts WHERE uid = :uid AND iid = :iid
            """,
            uid=uid,
            iid=iid
        )
        
        if existing_rows:
            # Item exists, update quantity
            current_cart_quantity = existing_rows[0][0]
            new_quantity = current_cart_quantity + quantity
            
            # Check if new quantity exceeds available inventory
            if new_quantity > available_quantity:
                return False  # Not enough inventory
            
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
        else:
            # New item, check if quantity is valid
            if quantity > available_quantity or quantity <= 0:
                return False  # Invalid quantity
            
            app.db.execute(
                """
                INSERT INTO Carts(uid, iid, quantity)
                VALUES(:uid, :iid, :quantity)
                """,
                uid=uid,
                iid=iid,
                quantity=quantity
            )
        
        return True

    @staticmethod
    def clear_cart(uid):
        """
        Remove all items from user's cart
        """
        app.db.execute(
            """
            DELETE FROM Carts WHERE uid = :uid
            """,
            uid=uid
        )

