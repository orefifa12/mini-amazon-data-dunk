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
    def get_rating_summary(sid):
        """Get rating summary (average and count) for a seller."""
        rows = app.db.execute(
            """
            SELECT 
                COUNT(*) as review_count,
                COALESCE(AVG(rating), 0) as avg_rating
            FROM SellerFeedback
            WHERE sid = :sid
            """,
            sid=sid
        )
        if rows and rows[0]:
            return {
                'review_count': rows[0][0] or 0,
                'avg_rating': float(rows[0][1]) if rows[0][1] else 0.0
            }
        return {'review_count': 0, 'avg_rating': 0.0}

    @staticmethod
    def get_all_by_sid(sid, sort_by='date'):
        """Get all feedback for a seller with sorting support (legacy, unpaginated)."""
        reviews, _ = SellerFeedback.get_all_by_sid_paginated(sid, sort_by=sort_by, page=1, per_page=10_000_000)
        return reviews

    @staticmethod
    def get_all_by_sid_paginated(sid, sort_by='date', page=1, per_page=10):
        """Get feedback for a seller with sorting and pagination support."""
        order_clause = "ORDER BY sf.time_submitted DESC"
        if sort_by == 'rating':
            order_clause = "ORDER BY sf.rating DESC, sf.time_submitted DESC"
        elif sort_by == 'rating_asc':
            order_clause = "ORDER BY sf.rating ASC, sf.time_submitted DESC"
        elif sort_by == 'date_asc':
            order_clause = "ORDER BY sf.time_submitted ASC"

        page = max(1, page)
        per_page = max(1, per_page)
        offset = (page - 1) * per_page

        total_rows = app.db.execute(
            """
            SELECT COUNT(*) FROM SellerFeedback WHERE sid = :sid
            """,
            sid=sid
        )[0][0]

        rows = app.db.execute(
            f"""
            SELECT sf.uid, sf.sid, sf.rating, sf.review_text, sf.time_submitted,
                   u.firstname, u.lastname
            FROM SellerFeedback sf
            JOIN Users u ON sf.uid = u.id
            WHERE sf.sid = :sid
            {order_clause}
            LIMIT :limit OFFSET :offset
            """,
            sid=sid,
            limit=per_page,
            offset=offset
        )
        reviews = [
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
        return reviews, total_rows

    @staticmethod
    def get_all_feedback_with_seller_info(uid):
        """Get all seller feedback with seller information for a user"""
        rows = app.db.execute(
            """
            SELECT sf.uid, sf.sid, sf.rating, sf.review_text, sf.time_submitted,
                   u.firstname, u.lastname
            FROM SellerFeedback sf
            JOIN Users u ON sf.sid = u.id
            WHERE sf.uid = :uid
            ORDER BY sf.time_submitted DESC
            """,
            uid=uid
        )
        return [
            {
                'uid': r[0],
                'sid': r[1],
                'rating': r[2],
                'review_text': r[3],
                'time_submitted': r[4],
                'seller_firstname': r[5],
                'seller_lastname': r[6],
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

