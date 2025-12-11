from flask import current_app as app
from decimal import Decimal


class Order:
    @staticmethod
    def seller_order_summaries(seller_id, q='', limit=20, offset=0):
        """
        Get order summaries for a specific seller.
        Filters by seller's line items only.
        Includes search functionality.
        """
        # Optional search by buyer name or city/state/postal
        where_extra = ''
        params = dict(seller_id=seller_id, limit=limit, offset=offset)
        if q:
            where_extra = """
            AND (
                o.ship_name ILIKE :q OR o.ship_city ILIKE :q OR o.ship_state ILIKE :q OR o.ship_postal ILIKE :q
            )
            """
            params['q'] = f"%{q}%"
        rows = app.db.execute(
            f"""
            SELECT s.seller_id, s.order_id, s.created_at, s.buyer_id,
                   s.ship_name, s.ship_addr1, s.ship_addr2, s.ship_city, s.ship_state, s.ship_postal, s.ship_country,
                   s.item_count, COALESCE(s.total_amount, 0) AS total_amount, s.seller_status
            FROM SellerOrderSummaries s
            JOIN Orders o ON o.id = s.order_id
            WHERE s.seller_id = :seller_id {where_extra}
            ORDER BY s.created_at DESC
            LIMIT :limit OFFSET :offset
            """, **params
        )
        return [
            {
                'order_id': r[1],
                'created_at': r[2],
                'buyer_id': r[3],
                'ship_name': r[4],
                'ship_addr1': r[5],
                'ship_addr2': r[6],
                'ship_city': r[7],
                'ship_state': r[8],
                'ship_postal': r[9],
                'ship_country': r[10],
                'item_count': r[11],
                'total_amount': r[12],
                'seller_status': r[13],
                'lines': Order.seller_order_lines(seller_id, r[1])
            } for r in rows
        ]

    @staticmethod
    def seller_order_lines(seller_id, order_id):
        """
        Get line items for a specific order, filtered by seller.
        Includes product name for better UX.
        """
        rows = app.db.execute(
            '''
            SELECT oi.line_no, oi.product_id, p.name, oi.quantity, oi.unit_price, oi.status, oi.fulfilled_at
            FROM OrderItems oi
            LEFT JOIN Products p ON oi.product_id = p.id
            WHERE oi.seller_id = :sid AND oi.order_id = :oid
            ORDER BY oi.line_no
            ''', sid=seller_id, oid=order_id
        )
        return [
            {
                'line_no': r[0],
                'product_id': r[1],
                'product_name': r[2] or f'Unknown Product (ID: {r[1]})',
                'quantity': r[3],
                'unit_price': r[4],
                'status': r[5],
                'fulfilled_at': r[6],
            } for r in rows
        ]

    @staticmethod
    def fulfill_line(order_id, line_no, seller_id):
        """
        Mark a line item as fulfilled.
        Idempotent operation (safe to call multiple times).
        DOES NOT modify inventory (stock was deducted at order creation).
        Enforces seller authorization.
        """
        rows_affected = app.db.execute(
            '''
            UPDATE OrderItems
            SET status = 'fulfilled', fulfilled_at = (CURRENT_TIMESTAMP AT TIME ZONE 'UTC')
            WHERE order_id = :oid AND line_no = :ln AND seller_id = :sid AND status = 'pending'
            RETURNING line_no
            ''', oid=order_id, ln=line_no, sid=seller_id
        )
        
        if not rows_affected:
            # Either already fulfilled, wrong seller, or doesn't exist
            # Check if exists
            existing = app.db.execute(
                '''
                SELECT status FROM OrderItems
                WHERE order_id = :oid AND line_no = :ln AND seller_id = :sid
                ''', oid=order_id, ln=line_no, sid=seller_id
            )
            if not existing:
                raise PermissionError("Line item not found or you don't have permission")
            elif existing[0][0] == 'fulfilled':
                # Already fulfilled - idempotent, no error
                pass
            elif existing[0][0] == 'canceled':
                raise ValueError("Cannot fulfill a cancelled item")
        
        # Optional: Update parent order status (buyer-level rollup)
        # This could be handled by buyer-side team or here
        Order._update_order_status(order_id)
    
    @staticmethod
    def cancel_line(order_id, line_no, seller_id):
        """
        Cancel a line item and restore inventory.
        Only allowed for pending items.
        Enforces seller authorization.
        """
        # Get line item details first
        line_item = app.db.execute(
            '''
            SELECT product_id, quantity, status
            FROM OrderItems
            WHERE order_id = :oid AND line_no = :ln AND seller_id = :sid
            ''', oid=order_id, ln=line_no, sid=seller_id
        )
        
        if not line_item:
            raise PermissionError("Line item not found or you don't have permission")
        
        product_id, quantity, status = line_item[0]
        
        if status == 'canceled':
            # Already cancelled - idempotent
            return
        elif status == 'fulfilled':
            raise ValueError("Cannot cancel an already fulfilled item")
        
        # Update status to cancelled
        app.db.execute(
            '''
            UPDATE OrderItems
            SET status = 'canceled'
            WHERE order_id = :oid AND line_no = :ln AND seller_id = :sid
            ''', oid=order_id, ln=line_no, sid=seller_id
        )
        
        # Restore inventory
        from .inventory import Inventory
        Inventory.restore_stock(seller_id, product_id, quantity)
        
        # Update parent order status
        Order._update_order_status(order_id)
    
    @staticmethod
    def _update_order_status(order_id):
        """
        Update the overall order status based on line items.
        Helper method called after fulfillment/cancellation.
        """
        # This is optional - could be buyer-side team's responsibility
        # For now, we'll update it to maintain consistency
        status_info = app.db.execute(
            '''
            SELECT 
                COUNT(*) FILTER (WHERE status = 'pending') as pending_count,
                COUNT(*) FILTER (WHERE status = 'fulfilled') as fulfilled_count,
                COUNT(*) FILTER (WHERE status = 'canceled') as canceled_count,
                COUNT(*) as total_count
            FROM OrderItems
            WHERE order_id = :oid
            ''', oid=order_id
        )
        
        if not status_info:
            return
        
        pending, fulfilled, canceled, total = status_info[0]
        
        # Determine new status
        if fulfilled == total:
            new_status = 'fulfilled'
        elif canceled == total:
            new_status = 'canceled'
        elif fulfilled > 0:
            new_status = 'partial'
        else:
            new_status = 'pending'
        
        app.db.execute(
            '''
            UPDATE Orders
            SET status = :status
            WHERE id = :oid
            ''', oid=order_id, status=new_status
        )

    @staticmethod
    def buyer_order_summaries(buyer_id, q='', limit=20, offset=0):
        """
        Returns order summaries for a specific buyer.
        Includes order total, number of items, status, date, and shipping information.
        Shows ALL items from ALL sellers in each order (buyer's complete view).
        """
        where_extra = ''
        params = dict(buyer_id=buyer_id, limit=limit, offset=offset)
        
        # If search query provided, search in order ID, shipping info, or product names
        if q:
            # Check if query is a number for exact order ID match
            try:
                exact_order_id = int(q)
                # For numeric queries, use exact match on order ID and partial match on other fields
                where_extra = """
                AND (
                    o.id = :exact_order_id
                    OR o.status::text ILIKE :q
                    OR o.ship_name ILIKE :q 
                    OR o.ship_city ILIKE :q 
                    OR o.ship_state ILIKE :q 
                    OR o.ship_postal ILIKE :q
                    OR EXISTS (
                        SELECT 1 FROM OrderItems oi2
                        JOIN Products p2 ON oi2.product_id = p2.id
                        WHERE oi2.order_id = o.id AND p2.name ILIKE :q
                    )
                    OR EXISTS (
                        SELECT 1 FROM OrderItems oi3
                        JOIN Users u ON oi3.seller_id = u.id
                        WHERE oi3.order_id = o.id 
                        AND (u.firstname || ' ' || u.lastname) ILIKE :q
                    )
                )
                """
                params['exact_order_id'] = exact_order_id
                params['q'] = f"%{q}%"
            except ValueError:
                # For non-numeric queries, use partial matching on all fields (no exact order ID match)
                where_extra = """
                AND (
                    o.status::text ILIKE :q
                    OR o.ship_name ILIKE :q 
                    OR o.ship_city ILIKE :q 
                    OR o.ship_state ILIKE :q 
                    OR o.ship_postal ILIKE :q
                    OR EXISTS (
                        SELECT 1 FROM OrderItems oi2
                        JOIN Products p2 ON oi2.product_id = p2.id
                        WHERE oi2.order_id = o.id AND p2.name ILIKE :q
                    )
                    OR EXISTS (
                        SELECT 1 FROM OrderItems oi3
                        JOIN Users u ON oi3.seller_id = u.id
                        WHERE oi3.order_id = o.id 
                        AND (u.firstname || ' ' || u.lastname) ILIKE :q
                    )
                )
                """
                params['q'] = f"%{q}%"

        rows = app.db.execute(
            f'''
            SELECT
                o.id AS order_id,
                o.created_at,
                o.status AS order_status,
                o.ship_name,
                o.ship_addr1,
                o.ship_addr2,
                o.ship_city,
                o.ship_state,
                o.ship_postal,
                o.ship_country,
                o.coupon_code,
                o.discount_amount,
                COALESCE(SUM(oi.quantity * oi.unit_price), 0) AS total_amount,
                COUNT(oi.line_no) AS item_count
            FROM Orders o
            LEFT JOIN OrderItems oi ON o.id = oi.order_id
            WHERE o.buyer_id = :buyer_id {where_extra}
            GROUP BY o.id, o.created_at, o.status, o.ship_name, o.ship_addr1, o.ship_addr2, 
                     o.ship_city, o.ship_state, o.ship_postal, o.ship_country,
                     o.coupon_code, o.discount_amount
            ORDER BY o.created_at DESC
            LIMIT :limit OFFSET :offset
            ''',
            **params
        )

        # Build summaries, filtering out self-purchases
        summaries = []
        for r in rows:
            order_id = r[0]
            # Get lines excluding items where buyer is also the seller
            lines = Order.buyer_order_lines(order_id, buyer_id)
            
            # Recalculate totals excluding self-purchases
            filtered_total = sum(Decimal(line['quantity']) * Decimal(line['unit_price']) for line in lines)
            filtered_count = len(lines)
            discount_amount = Decimal(r[11] or 0)
            net_total = filtered_total - discount_amount
            if net_total < 0:
                net_total = Decimal('0')
            
            summaries.append({
                'order_id': order_id,
                'created_at': r[1],
                'order_status': r[2],
                'ship_name': r[3],
                'ship_addr1': r[4],
                'ship_addr2': r[5],
                'ship_city': r[6],
                'ship_state': r[7],
                'ship_postal': r[8],
                'ship_country': r[9],
                'coupon_code': r[10],
                'discount_amount': discount_amount,
                'total_amount': filtered_total,
                'net_total': net_total,
                'item_count': filtered_count,
                'lines': lines
            })
        
        # Filter out orders that have no items after excluding self-purchases
        return [s for s in summaries if s['item_count'] > 0]

    @staticmethod
    def buyer_order_lines(order_id, buyer_id):
        """
        Get all line items for a specific order (buyer's view).
        Excludes items where the buyer is also the seller (self-purchases).
        Includes product name and seller name.
        """
        rows = app.db.execute(
            '''
            SELECT 
                oi.line_no, 
                oi.product_id, 
                p.name AS product_name,
                oi.seller_id,
                u.firstname || ' ' || u.lastname AS seller_name,
                oi.quantity, 
                oi.unit_price, 
                oi.status, 
                oi.fulfilled_at
            FROM OrderItems oi
            LEFT JOIN Products p ON oi.product_id = p.id
            LEFT JOIN Users u ON oi.seller_id = u.id
            WHERE oi.order_id = :oid AND oi.seller_id != :buyer_id
            ORDER BY oi.line_no
            ''', 
            oid=order_id,
            buyer_id=buyer_id
        )
        return [
            {
                'line_no': r[0],
                'product_id': r[1],
                'product_name': r[2] or f'Unknown Product (ID: {r[1]})',
                'seller_id': r[3],
                'seller_name': r[4] or 'Unknown Seller',
                'quantity': r[5],
                'unit_price': r[6],
                'status': r[7],
                'fulfilled_at': r[8],
            } for r in rows
        ]

