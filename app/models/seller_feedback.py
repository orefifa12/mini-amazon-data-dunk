from flask import current_app as app
from datetime import datetime

class SellerFeedback:
    @staticmethod
    def get_by_uid_and_sid(uid, sid):
        """Get feedback for a user and a seller."""
        rows = app.db.execute(
            """
            SELECT * FROM SellerFeedback WHERE uid = :uid AND sid = :sid
            """,
            uid=uid, 
            sid=sid
        )
        return rows[0] if rows else None

    @staticmethod
    def add_or_update_feedback(uid, sid, rating, review_text):
        """Add or update feedback for a seller."""
        existing_feedback = SellerFeedback.get_by_uid_and_sid(uid, sid)

        if existing_feedback:
            # Update the feedback
            app.db.execute(
                """
                UPDATE SellerFeedback 
                SET rating = :rating, review_text = :review_text, 
                    time_submitted = :time_submitted 
                WHERE uid = :uid AND sid = :sid
                """,
                uid=uid, 
                sid=sid, 
                rating=rating, 
                review_text=review_text,
                time_submitted=datetime.now()
            )
        else:
            # Add the feedback
            app.db.execute(
                """
                INSERT INTO SellerFeedback (uid, sid, rating, review_text, time_submitted) 
                VALUES (:uid, :sid, :rating, :review_text, :time_submitted)
                """,
                uid=uid, 
                sid=sid, 
                rating=rating, 
                review_text=review_text, 
                time_submitted=datetime.now()
            )
        return True

    @staticmethod
    def delete_feedback(uid, sid):
        """Delete feedback for a seller."""
        app.db.execute(
            """
            DELETE FROM SellerFeedback 
            WHERE uid = :uid AND sid = :sid
            """,
            sid=sid, uid=uid
        )
        return True

    @staticmethod
    def get_all_by_sid(sid):
        """Get all feedback for a seller."""
        rows = app.db.execute(
            """
            SELECT sf.uid, sf.sid, sf.rating, sf.review_text, sf.time_submitted,
                   u.firstname, u.lastname
            FROM SellerFeedback sf
            JOIN Users u ON sf.uid = u.id
            WHERE sf.sid = :sid
            ORDER BY sf.time_submitted DESC
            """,
            sid=sid
        )
        return [
            {
                'uid': r[0],
                'sid': r[1],
                'rating': r[2],
                'review_text': r[3],
                'time_submitted': r[4],
                'reviewer_firstname': r[5],
                'reviewer_lastname': r[6],
            } for r in rows
        ]

    @staticmethod
    def has_ordered_from_seller(uid, sid):
        """Check if user has ordered from seller."""
        rows = app.db.execute(
            """
            SELECT COUNT(*) 
            FROM OrderItems oi
            JOIN Orders o ON oi.order_id = o.id
            WHERE o.buyer_id = :uid AND oi.seller_id = :sid
            """,
            uid=uid, sid=sid
        )
        return rows[0][0] > 0 if rows else False

