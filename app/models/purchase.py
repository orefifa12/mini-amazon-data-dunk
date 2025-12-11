from flask import current_app as app


class Purchase:
    def __init__(self, id, uid, pid, time_purchased, shipping_status='Pending', delivery_date=None):
        self.id = id
        self.uid = uid
        self.pid = pid
        self.time_purchased = time_purchased
        self.shipping_status = shipping_status
        self.delivery_date = delivery_date

    @staticmethod
    def get(id):
        rows = app.db.execute('''
SELECT id, uid, pid, time_purchased, shipping_status, delivery_date
FROM Purchases
WHERE id = :id
''',
                              id=id)
        return Purchase(*(rows[0])) if rows else None

    @staticmethod
    def get_all_by_uid_since(uid, since):
        rows = app.db.execute("""
            SELECT id, uid, pid, time_purchased, shipping_status, delivery_date
            FROM Purchases
            WHERE uid = :uid AND time_purchased >= :since
            ORDER BY time_purchased DESC
        """, uid=uid, since=since)
        return [Purchase(*row) for row in rows]
        
    @staticmethod
    def has_purchased_product(uid, pid):
        """
        Check if a user has purchased a specific product.
        Checks both Purchases table and OrderItems (through Orders).
        Returns True if user has purchased the product, False otherwise.
        """
        # Check Purchases table
        purchase_rows = app.db.execute("""
            SELECT COUNT(*) FROM Purchases
            WHERE uid = :uid AND pid = :pid
        """, uid=uid, pid=pid)
        
        if purchase_rows and purchase_rows[0][0] > 0:
            return True
        
        # Check OrderItems through Orders (if user has ordered this product)
        order_rows = app.db.execute("""
            SELECT COUNT(*) FROM OrderItems oi
            JOIN Orders o ON o.id = oi.order_id
            WHERE o.buyer_id = :uid AND oi.product_id = :pid
            AND oi.status != 'canceled'
        """, uid=uid, pid=pid)
        
        if order_rows and order_rows[0][0] > 0:
            return True
        
        return False
