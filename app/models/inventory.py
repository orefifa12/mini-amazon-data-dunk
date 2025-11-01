from flask import current_app as app
from .product import Product


class Inventory:
    @staticmethod
    def products_for_seller(sid):
        rows = app.db.execute('''
SELECT p.id, p.name, p.price, p.available
FROM Inventory i
JOIN Products p ON p.id = i.pid
WHERE i.sid = :sid AND i.quantity > 0
ORDER BY p.id
''', sid=sid)
        return [Product(*row) for row in rows]

    @staticmethod
    def list_with_quantity(sid):
        """Return tuples (pid, name, price, available, quantity) for a seller."""
        rows = app.db.execute(
            '''
            SELECT p.id, p.name, p.price, p.available, i.quantity
            FROM Inventory i
            JOIN Products p ON p.id = i.pid
            WHERE i.sid = :sid
            ORDER BY p.name
            ''', sid=sid
        )
        return rows

    @staticmethod
    def add_product(sid, pid, quantity):
        """Add a product to inventory or bump quantity if exists."""
        # Upsert behavior
        app.db.execute(
            '''
            INSERT INTO Inventory(sid, pid, quantity)
            VALUES (:sid, :pid, :q)
            ON CONFLICT (sid, pid)
            DO UPDATE SET quantity = Inventory.quantity + EXCLUDED.quantity
            ''', sid=sid, pid=pid, q=max(0, int(quantity))
        )

    @staticmethod
    def update_quantity(sid, pid, quantity):
        q = max(0, int(quantity))
        app.db.execute(
            '''
            UPDATE Inventory SET quantity = :q
            WHERE sid = :sid AND pid = :pid
            ''', sid=sid, pid=pid, q=q
        )

    @staticmethod
    def remove(sid, pid):
        app.db.execute(
            '''DELETE FROM Inventory WHERE sid = :sid AND pid = :pid''',
            sid=sid, pid=pid
        )
