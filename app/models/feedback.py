from flask import current_app as app


class Feedback:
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
        rows = app.db.execute('''
SELECT f.id, f.uid, f.pid, f.rating, f.review_text, f.time_submitted
FROM ProductFeedback f
WHERE f.uid = :uid
ORDER BY f.time_submitted DESC
LIMIT :limit
''',
                              uid=uid, limit=limit)
        return [Feedback(*row) for row in rows]

    @staticmethod
    def get_feedback_with_product_info(uid, limit=5):
        """Get recent feedback with product information for better display"""
        rows = app.db.execute('''
SELECT f.id, f.uid, f.pid, f.rating, f.review_text, f.time_submitted,
       p.name as product_name, p.price as product_price
FROM ProductFeedback f
JOIN Products p ON f.pid = p.id
WHERE f.uid = :uid
ORDER BY f.time_submitted DESC
LIMIT :limit
''',
                              uid=uid, limit=limit)
        return rows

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