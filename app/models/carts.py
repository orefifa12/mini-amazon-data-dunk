from flask import current_app as app, jsonify
from .user import User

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
    def create_order(uid, coupon_code=None):
        cart = Carts.get_user_cart(uid)
        if not cart:
            return None, 'Your cart is empty.'
    
        # Get buyer's current balance
        buyer = User.get(uid)
        if not buyer:
            return None, 'User not found.'
        
        buyer_balance = float(buyer.balance) if buyer.balance else 0.0

        # Step 0: Apply coupon if provided
        discount_amount = 0.0
        applied_coupon_code = None
        if coupon_code:
            from .coupon import Coupon
            discounted_items, discount_amount, coupon_info = Coupon.apply_to_cart(cart, coupon_code)
            if discount_amount > 0 and coupon_info:
                applied_coupon_code = coupon_code.upper().strip()
                # Use discounted items for calculations
                cart = discounted_items

        # Step 1: Validate inventory quantities (re-check current state)
        total_cost = 0.0
        seller_totals = {}  # Track how much each seller should receive
        
        for item in cart:
            # Re-check inventory quantity
            inventory_check = app.db.execute(
                """
                SELECT quantity, price, sid FROM Inventory WHERE id = :iid
                """,
                iid=item['iid']
            )
            
            if not inventory_check:
                return None, f"Item '{item['name']}' is no longer available."
            
            available_qty, current_price, seller_id = inventory_check[0]
            
            # Check if quantity is still sufficient
            if item['quantity'] > available_qty:
                return None, f"Insufficient inventory for '{item['name']}'. Only {available_qty} available."
            
            # Calculate item total (use discounted price if available)
            if 'discounted_price' in item:
                item_total = float(item['discounted_price'])
            else:
                item_total = float(current_price) * item['quantity']
            total_cost += item_total
            
            # Track seller totals (before discount, sellers get full price)
            seller_item_total = float(current_price) * item['quantity']
            if seller_id not in seller_totals:
                seller_totals[seller_id] = 0.0
            seller_totals[seller_id] += seller_item_total

        # Step 2: Validate buyer balance (after discount)
        if buyer_balance < total_cost:
            return None, f'Insufficient balance. You have ${buyer_balance:.2f}, but need ${total_cost:.2f}.'

        # Step 3: Create Order
        # Get shipping info from user (use address or defaults)
        user_address = buyer.address or ''
        # Parse address or use defaults
        ship_name = f"{buyer.firstname} {buyer.lastname}"
        ship_addr1 = user_address if user_address else ''
        ship_city = ''
        ship_state = ''
        ship_postal = ''
        ship_country = ''

        order_rows = app.db.execute(
            """
            INSERT INTO Orders (buyer_id, ship_name, ship_addr1, ship_city, ship_state, ship_postal, ship_country, status, coupon_code, discount_amount)
            VALUES (:buyer_id, :ship_name, :ship_addr1, :ship_city, :ship_state, :ship_postal, :ship_country, 'pending', :coupon_code, :discount_amount)
            RETURNING id
            """,
            buyer_id=uid,
            ship_name=ship_name,
            ship_addr1=ship_addr1,
            ship_city=ship_city,
            ship_state=ship_state,
            ship_postal=ship_postal,
            ship_country=ship_country,
            coupon_code=applied_coupon_code,
            discount_amount=discount_amount
        )
        
        if not order_rows:
            return None, 'Failed to create order.'
        
        order_id = order_rows[0][0]
        
        # Step 4: Create OrderItems and update inventory
        line_no = 1
        for item in cart:
            # Get current inventory info
            inv_info = app.db.execute(
                """
                SELECT sid, price FROM Inventory WHERE id = :iid
                """,
                iid=item['iid']
            )
            seller_id, unit_price = inv_info[0]
            
            # Create OrderItem
            app.db.execute(
                """
                INSERT INTO OrderItems (order_id, line_no, seller_id, product_id, quantity, unit_price, status)
                VALUES (:order_id, :line_no, :seller_id, :product_id, :quantity, :unit_price, 'pending')
                """,
                order_id=order_id,
                line_no=line_no,
                seller_id=seller_id,
                product_id=item['pid'],
                quantity=item['quantity'],
                unit_price=unit_price
            )
            
            # Decrease inventory quantity
            app.db.execute(
                """
                UPDATE Inventory
                SET quantity = quantity - :qty
                WHERE id = :iid
                """,
                qty=item['quantity'],
                iid=item['iid']
            )
            
            line_no += 1
        
        # Step 5: Update balances
        # Decrease buyer balance
        app.db.execute(
            """
            UPDATE Users
            SET balance = balance - :amount
            WHERE id = :uid
            """,
            amount=total_cost,
            uid=uid
        )
        
        # Increase each seller's balance
        for seller_id, amount in seller_totals.items():
            app.db.execute(
                """
                UPDATE Users
                SET balance = balance + :amount
                WHERE id = :sid
                """,
                amount=amount,
                sid=seller_id
            )
        
        # Step 6: Clear cart
        Carts.clear_cart(uid)
        
        # Step 7: Increment coupon usage if applied
        if applied_coupon_code:
            from .coupon import Coupon
            Coupon.increment_usage(applied_coupon_code)
        
        return order_id, None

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

