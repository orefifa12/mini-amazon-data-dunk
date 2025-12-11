from flask import current_app as app
from datetime import datetime
import logging 

class ProductFeedback:
    def __init__(self, id, uid, pid, rating, review_text, time_submitted):
        self.id = id
        self.uid = uid
        self.pid = pid
        self.rating = rating
        self.review_text = review_text
        self.time_submitted = time_submitted

    @staticmethod
    def get_recent_by_uid(uid, limit=5):
        """Get the most recent feedback posts by a user ID"""
        rows = app.db.execute(
        ''' SELECT f.id, f.uid, f.pid, f.rating, f.review_text, f.time_submitted,
        p.name as product_name, i.price as product_price
        FROM ProductFeedback f
        JOIN Products p ON f.pid = p.id
        LEFT JOIN Inventory i ON p.main_sid = i.sid AND p.id = i.pid
        WHERE f.uid = :uid
        ORDER BY f.time_submitted DESC
        LIMIT :limit
        '''
        ,
        uid=uid,
        limit=limit)
        return [ProductFeedback(*row) for row in rows]

    @staticmethod
    def get_recent_reviews(limit=10):
        """Get recent reviews with product and user information for main page display"""
        rows = app.db.execute('''
            SELECT f.id, f.uid, f.pid, f.rating, f.review_text, f.time_submitted,
            p.name as product_name, p.price as product_price,
            u.firstname, u.lastname
            FROM ProductFeedback f
            JOIN Products p ON f.pid = p.id
            JOIN Users u ON f.uid = u.id
            ORDER BY f.time_submitted DESC
            LIMIT :limit
            ''',
            limit=limit)
        return rows

    @staticmethod
    def get_all_by_pid(pid):
        """
        Get all feedback for a product.
        """
        rows = app.db.execute(
            """
            SELECT f.id, f.uid, f.pid, f.rating, f.review_text, f.time_submitted,
            p.name as product_name, u.firstname as firstname, u.lastname as lastname
            FROM ProductFeedback f
            JOIN Products p ON f.pid = p.id
            JOIN Users u ON f.uid = u.id
            WHERE f.pid = :pid
            ORDER BY f.time_submitted DESC
            """,
            pid=pid
        )
        return rows

    @staticmethod
    def get_by_uid_and_pid(uid, pid):
        """
        Get feedback for a user and a product.
        """
        rows = app.db.execute(
            """
            SELECT * FROM ProductFeedback WHERE uid = :uid AND pid = :pid
            """,
            uid=uid, 
            pid=pid
        )
        return rows
    @staticmethod
    def add_or_update_feedback(uid, pid, rating, review_text):
        """
        Add or Update feedback for a product.
        If the feedback already exists, update it.
        If the feedback does not exist, add it.
        """
        existing_feedback = ProductFeedback.get_by_uid_and_pid(uid, pid)

        if existing_feedback and len(existing_feedback) > 0:
            #update the feedback
            rows = app.db.execute(
                """
                UPDATE ProductFeedback SET rating = :rating, review_text = :review_text, time_submitted = :time_submitted WHERE uid = :uid AND pid = :pid
                """,
                uid=uid, 
                pid=pid, 
                rating=rating, 
                review_text=review_text,
                time_submitted=datetime.now()
            )
        else:
            #add the feedback
            rows = app.db.execute(
                """
                INSERT INTO ProductFeedback (pid, uid, rating, review_text, time_submitted) VALUES (:pid, :uid, :rating, :review_text, :time_submitted)
                """,
                pid=pid, 
                uid=uid, 
                rating=rating, 
                review_text=review_text, 
                time_submitted=datetime.now()
            )
        return True

    @staticmethod
    def delete_feedback(uid, pid):
        """
        This is the method to delete feedback
        """
        rows = app.db.execute(
                """
                DELETE FROM ProductFeedback 
                WHERE uid = :uid AND pid = :pid
                """,
                pid=pid, uid=uid
            )
        return True
    @staticmethod
    def get_feedback_with_product_info(uid, limit=5):
        """Get feedback with product information for a user (with limit)"""
        rows = app.db.execute('''
        SELECT f.id, f.uid, f.pid, f.rating, f.review_text, f.time_submitted,
        p.name as product_name, i.price as product_price
        FROM ProductFeedback f
        JOIN Products p ON f.pid = p.id
        LEFT JOIN Inventory i ON p.main_sid = i.sid AND p.id = i.pid
        WHERE f.uid = :uid
        ORDER BY f.time_submitted DESC
        LIMIT :limit
        ''',
        uid=uid,
        limit=limit)
        # Convert tuples to dictionaries for easier template access
        return [{
            'id': row[0],
            'uid': row[1],
            'pid': row[2],
            'rating': row[3],
            'review_text': row[4],
            'time_submitted': row[5],
            'product_name': row[6],
            'product_price': row[7]
        } for row in rows]

    @staticmethod
    def get_all_feedback_with_product_info(uid):
        """Get all feedback with product information for a user (no limit)"""
        rows = app.db.execute('''
        SELECT f.id, f.uid, f.pid, f.rating, f.review_text, f.time_submitted,
        p.name as product_name, i.price as product_price
        FROM ProductFeedback f
        JOIN Products p ON f.pid = p.id
        LEFT JOIN Inventory i ON p.main_sid = i.sid AND p.id = i.pid
        WHERE f.uid = :uid
        ORDER BY f.time_submitted DESC
        ''',
        uid=uid)
        # Convert tuples to dictionaries for easier template access
        return [{
            'id': row[0],
            'uid': row[1],
            'pid': row[2],
            'rating': row[3],
            'review_text': row[4],
            'time_submitted': row[5],
            'product_name': row[6],
            'product_price': row[7]
        } for row in rows]

    @staticmethod
    def has_user_purchased_product(uid, pid):
        """
        Check if a user has purchased a product.
        Checks both the Purchases table (old) and OrderItems table (new ).
        Returns True if the user has purchased the product, False otherwise.
        """
        # Check Purchases table (legacy system)
        purchase_rows = app.db.execute(
            """
            SELECT COUNT(*) FROM Purchases 
            WHERE uid = :uid AND pid = :pid
            """,
            uid=uid,
            pid=pid
        )
        if purchase_rows and purchase_rows[0][0] > 0:
            return True
        
        # Check OrderItems table (new system)
        # User must be the buyer and the order item must not be canceled
        order_rows = app.db.execute(
            """
            SELECT COUNT(*) 
            FROM OrderItems oi
            JOIN Orders o ON oi.order_id = o.id
            WHERE o.buyer_id = :uid 
            AND oi.product_id = :pid 
            AND oi.status != 'canceled'
            AND oi.seller_id != :uid
            """,
            uid=uid,
            pid=pid
        )
        if order_rows and order_rows[0][0] > 0:
            return True
        
        return False

    