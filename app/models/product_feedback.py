from flask import current_app as app
from datetime import datetime 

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
    def get_all_by_pid(pid, sort_by='date'):
        """
        Get all feedback for a product with sorting support.
        
        Args:
            pid: Product ID
            sort_by: 'date' (default, newest first), 'rating' (highest first), 
                     'rating_asc' (lowest first), or 'date_asc' (oldest first)
        """
        order_clause = "ORDER BY f.time_submitted DESC"
        if sort_by == 'rating':
            order_clause = "ORDER BY f.rating DESC, f.time_submitted DESC"
        elif sort_by == 'rating_asc':
            order_clause = "ORDER BY f.rating ASC, f.time_submitted DESC"
        elif sort_by == 'date_asc':
            order_clause = "ORDER BY f.time_submitted ASC"
        
        rows = app.db.execute(
            f"""
            SELECT f.id, f.uid, f.pid, f.rating, f.review_text, f.time_submitted,
            p.name as product_name, u.firstname as firstname, u.lastname as lastname
            FROM ProductFeedback f
            JOIN Products p ON f.pid = p.id
            JOIN Users u ON f.uid = u.id
            WHERE f.pid = :pid
            {order_clause}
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