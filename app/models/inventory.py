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
