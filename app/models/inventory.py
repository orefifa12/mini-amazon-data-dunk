from flask import current_app as app
from .product import Product


class Inventory:
    def __init__(self, id, name, price, quantity):
        self.id = id
        self.name = name
        self.price = price
        self.quantity = quantity

    @staticmethod
    def products_for_seller(sid):
        rows = app.db.execute(
            '''
            SELECT p.id, p.name, price, quantity
            FROM Inventory i
            JOIN Products p ON p.id = i.pid
            WHERE i.sid = :sid AND i.quantity > 0
            ORDER BY p.id
            ''',
            sid=sid
        )
        return [Inventory(*row) for row in rows]
