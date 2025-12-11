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
        """
        Get all products a seller has in stock (>0) with rich product info.
        """
        rows = app.db.execute(
            """
            SELECT
                p.id,
                p.name,
                i.price,
                i.quantity,
                p.cid,
                p.description,
                p.main_sid
            FROM Inventory i
            JOIN Products p ON p.id = i.pid
            WHERE i.sid = :sid AND i.quantity > 0
            ORDER BY p.name
            """,
            sid=sid,
        )
        return [Product(*row) for row in rows]

    @staticmethod
    def list_with_quantity(sid, limit=None, offset=None):
        """
        Return tuples (pid, name, base_price, quantity, seller_price) for a seller.
        Supports optional pagination to keep the inventory page responsive.
        """
        limit_clause = ""
        params = {"sid": sid}
        if limit is not None:
            limit_clause += " LIMIT :limit"
            params["limit"] = int(limit)
        if offset is not None:
            limit_clause += " OFFSET :offset"
            params["offset"] = int(offset)

        rows = app.db.execute(
            f"""
            SELECT p.id, p.name, i.price, i.quantity, i.price
            FROM Inventory i
            JOIN Products p ON p.id = i.pid
            WHERE i.sid = :sid
            ORDER BY p.name
            {limit_clause}
            """,
            **params,
        )
        return rows

    @staticmethod
    def count_for_seller(sid):
        """Count how many products a seller has in inventory."""
        rows = app.db.execute(
            """SELECT COUNT(*) FROM Inventory WHERE sid = :sid""",
            sid=sid,
        )
        return rows[0][0] if rows else 0

    @staticmethod
    def product_ids_for_seller(sid):
        """Get a set of product IDs already in a seller's inventory."""
        rows = app.db.execute(
            """SELECT pid FROM Inventory WHERE sid = :sid""",
            sid=sid,
        )
        return {r[0] for r in rows}

    @staticmethod
    def add_product(sid, pid, quantity, price=None):
        """
        Add a product to inventory with seller-specific price.
        Prevents duplicates via composite unique constraint.
        Validates quantity >= 0 and price >= 0.
        """
        quantity = int(quantity)

        if quantity < 0:
            raise ValueError("Quantity must be >= 0")

        product = Product.get(pid)
        if not product:
            raise ValueError("Invalid product ID")

        # If seller didn't provide a price, fall back to the product's base price
        if price is None or str(price).strip() == "":
            price = product.price
        else:
            price = float(price)

        if price is None:
            raise ValueError("Price is required for this product")
        if price < 0:
            raise ValueError("Price must be >= 0")

        existing = app.db.execute(
            """SELECT id FROM Inventory WHERE sid = :sid AND pid = :pid""",
            sid=sid,
            pid=pid,
        )

        if existing:
            raise ValueError(f"You are already selling '{product.name}'. Use update instead.")

        try:
            app.db.execute(
                """
                INSERT INTO Inventory(sid, pid, quantity, price)
                VALUES (:sid, :pid, :q, :price)
                """,
                sid=sid,
                pid=pid,
                q=quantity,
                price=price,
            )
        except Exception as e:
            if "duplicate" in str(e).lower() or "unique" in str(e).lower():
                raise ValueError("You are already selling this product")
            raise

    @staticmethod
    def update_quantity(sid, pid, quantity=None, price=None):
        """
        Update quantity and/or price for seller's inventory.
        Enforces authorization via WHERE clause.
        Atomic operation.
        """
        if quantity is None and price is None:
            raise ValueError("No changes provided")

        updates = []
        params = {"sid": sid, "pid": pid}

        if quantity is not None:
            quantity = int(quantity)
            if quantity < 0:
                raise ValueError("Quantity must be >= 0")
            updates.append("quantity = :q")
            params["q"] = quantity

        if price is not None:
            price = float(price)
            if price < 0:
                raise ValueError("Price must be >= 0")
            updates.append("price = :price")
            params["price"] = price

        set_clause = ", ".join(updates)
        rows_affected = app.db.execute(
            f"""
            UPDATE Inventory
            SET {set_clause}
            WHERE sid = :sid AND pid = :pid
            RETURNING id
            """,
            **params,
        )

        if not rows_affected:
            raise ValueError("Product not found in your inventory")

    @staticmethod
    def remove(sid, pid):
        """
        Remove a product from seller's inventory.
        Only allowed if no pending orders reference it.
        """
        pending = app.db.execute(
            """
            SELECT COUNT(*)
            FROM OrderItems
            WHERE seller_id = :sid AND product_id = :pid AND status = 'pending'
            """,
            sid=sid,
            pid=pid,
        )

        if pending and pending[0][0] > 0:
            raise ValueError("Cannot delete: you have pending orders for this product")

        rows_affected = app.db.execute(
            """DELETE FROM Inventory WHERE sid = :sid AND pid = :pid RETURNING id""",
            sid=sid,
            pid=pid,
        )

        if not rows_affected:
            raise ValueError("Product not found in your inventory")

    @staticmethod
    def get_price(sid, pid):
        """Get seller's price for a product."""
        rows = app.db.execute(
            """SELECT price FROM Inventory WHERE sid = :sid AND pid = :pid""",
            sid=sid,
            pid=pid,
        )
        return rows[0][0] if rows else None

    @staticmethod
    def check_and_deduct(sid, pid, quantity):
        """
        Check if sufficient stock exists and deduct atomically.
        Used during order creation (buyer-side team's responsibility).
        Returns True if successful, False if insufficient stock.
        """
        quantity = int(quantity)
        if quantity <= 0:
            return False

        rows_affected = app.db.execute(
            """
            UPDATE Inventory
            SET quantity = quantity - :q
            WHERE sid = :sid AND pid = :pid AND quantity >= :q
            RETURNING quantity
            """,
            sid=sid,
            pid=pid,
            q=quantity,
        )

        return len(rows_affected) > 0

    @staticmethod
    def restore_stock(sid, pid, quantity):
        """
        Restore stock when order is cancelled.
        Used by seller cancellation feature.
        """
        quantity = int(quantity)
        if quantity <= 0:
            return

        app.db.execute(
            """
            UPDATE Inventory
            SET quantity = quantity + :q
            WHERE sid = :sid AND pid = :pid
            """,
            sid=sid,
            pid=pid,
            q=quantity,
        )

    @staticmethod
    def get_inventory_for_product(product_id):
        # case where product ID is null
        if not product_id: return []

        inventory = app.db.execute(
            """
            SELECT i.id, i.sid, i.quantity, i.price, u.firstname, u.lastname
            FROM Inventory i
            LEFT JOIN Users u ON u.id = i.sid
            WHERE i.pid = :pid
            """,
            pid=product_id
        )

        # case with no matches
        return [
            {
                "id": row[0],
                "sid": row[1],
                "quantity": row[2],
                "price": row[3],
                "firstname": row[4],
                "lastname": row[5]
            }
            for row in inventory
        ]
