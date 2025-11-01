from flask import current_app as app


class Order:
    @staticmethod
    def seller_order_summaries(seller_id, q='', limit=20, offset=0):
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
        rows = app.db.execute(
            '''
            SELECT line_no, product_id, quantity, unit_price, status, fulfilled_at
            FROM OrderItems
            WHERE seller_id = :sid AND order_id = :oid
            ORDER BY line_no
            ''', sid=seller_id, oid=order_id
        )
        return [
            {
                'line_no': r[0],
                'product_id': r[1],
                'quantity': r[2],
                'unit_price': r[3],
                'status': r[4],
                'fulfilled_at': r[5],
            } for r in rows
        ]

    @staticmethod
    def fulfill_line(order_id, line_no, seller_id):
        app.db.execute(
            '''
            UPDATE OrderItems
            SET status = 'fulfilled', fulfilled_at = (CURRENT_TIMESTAMP AT TIME ZONE 'UTC')
            WHERE order_id = :oid AND line_no = :ln AND seller_id = :sid AND status = 'pending'
            ''', oid=order_id, ln=line_no, sid=seller_id
        )
        # Optionally roll up Orders.status (buyer-level) here if needed
